"""Run default and locally extended Presidio configurations."""

import csv
from pathlib import Path

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "prompts.csv"
RESULTS = ROOT / "results"

CUSTOM_RECOGNIZERS = [
    PatternRecognizer(
        supported_entity="PAK_CNIC",
        name="Synthetic Pakistani CNIC pattern",
        patterns=[Pattern("cnic", r"\b\d{5}-\d{7}-\d\b", 0.9)],
        context=["cnic", "identity", "national identity"],
    ),
    PatternRecognizer(
        supported_entity="PAK_IBAN",
        name="Pakistani IBAN structure pattern",
        patterns=[Pattern("iban", r"\bPK\d{2}[A-Z]{4}\d{16}\b", 0.9)],
        context=["iban", "account", "bank"],
    ),
    PatternRecognizer(
        supported_entity="API_SECRET",
        name="Synthetic key and credential patterns",
        patterns=[
            Pattern("credential assignment", r"\b(?:API_KEY|secret|password|token)\s*=\s*[^\s,;]+", 0.75),
            Pattern("demo token", r"\b(?:DEMO_NOT_REAL_[A-Z0-9_]+|sk-test-[A-Z0-9]+)\b", 0.85),
        ],
        context=["api", "key", "secret", "password", "token", "config"],
    ),
    PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        name="Pakistani phone pattern",
        patterns=[Pattern("pk phone", r"(?<!\w)(?:\+?92[\s-]?)?3\d{2}[\s-]?\d{7}(?!\w)", 0.8)],
        context=["phone", "mobile", "contact", "number", "telephone", "call"],
    ),
]


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def detect(configuration: str) -> list[dict]:
    analyzer = AnalyzerEngine()
    if configuration == "extended":
        for recognizer in CUSTOM_RECOGNIZERS:
            analyzer.registry.add_recognizer(recognizer)

    detections = []
    with DATA.open(newline="", encoding="utf-8") as handle:
        for prompt in csv.DictReader(handle):
            results = analyzer.analyze(text=prompt["text"], language="en")
            seen = set()
            for result in results:
                key = (result.start, result.end, result.entity_type)
                if key in seen:
                    continue
                seen.add(key)
                detections.append({
                    "id": prompt["id"],
                    "language": prompt["language"],
                    "category": prompt["category"],
                    "text": prompt["text"],
                    "entity_type": result.entity_type,
                    "start": result.start,
                    "end": result.end,
                    "value": prompt["text"][result.start:result.end],
                    "score": round(float(result.score), 4),
                    "exact_gold_match": str(result.start == int(prompt["gold_start"]) and result.end == int(prompt["gold_end"])).lower(),
                })
    write_csv(RESULTS / f"{configuration}_results.csv", detections)
    return detections


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    for configuration in ("baseline", "extended"):
        detections = detect(configuration)
        print(f"{configuration}: wrote {len(detections)} detections")


if __name__ == "__main__":
    main()
