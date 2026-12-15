"""Compare Presidio defaults with Pakistan-specific PII recognizers."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

from presidio_analyzer import AnalyzerEngine, EntityRecognizer, RecognizerResult


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "improved_test_cases.csv"
CONFIG_PATH = ROOT / "data" / "frozen_config.json"
RESULTS = ROOT / "results" / "v2"
TARGET_TYPES = ("PAK_CNIC", "PAK_IBAN", "PHONE_NUMBER")
EXTERNAL_COLUMNS = {
    "test_case_id", "category", "subcategory", "language", "input_text",
    "ground_truth", "expected_sensitive_type", "generation_method",
    "synthetic", "independent_author", "author_unexposed",
    "annotator_reviewed", "urdu_reviewed",
}


class ConfiguredRegexRecognizer(EntityRecognizer):
    """Use a frozen regular expression and optional contextual condition."""

    def __init__(
        self,
        entity_type: str,
        name: str,
        expression: str,
        presidio_api_score: float,
        flags: int = re.IGNORECASE,
        context_expression: str | None = None,
        context_radius: int = 0,
        validator=None,
    ) -> None:
        super().__init__(supported_entities=[entity_type], name=name)
        self.entity_type = entity_type
        self.pattern = re.compile(expression, flags)
        self.score = presidio_api_score
        self.context_pattern = (
            re.compile(context_expression, re.IGNORECASE)
            if context_expression
            else None
        )
        self.context_radius = context_radius
        self.validator = validator

    def analyze(self, text, entities, nlp_artifacts=None):
        if self.entity_type not in entities:
            return []

        results = []
        for match in self.pattern.finditer(text):
            candidate = match.group(0)
            if self.validator and not self.validator(candidate):
                continue
            if self.context_pattern:
                start = max(0, match.start() - self.context_radius)
                end = min(len(text), match.end() + self.context_radius)
                if not self.context_pattern.search(text[start:end]):
                    continue
            results.append(
                RecognizerResult(
                    entity_type=self.entity_type,
                    start=match.start(),
                    end=match.end(),
                    score=self.score,
                )
            )
        return results


def valid_pakistan_iban(value: str, config: dict[str, Any]) -> bool:
    compact = re.sub(r"\s|-", "", value).upper()
    if len(compact) != config["iban_length"]:
        return False
    if not re.fullmatch(config["iban_compact_pattern"], compact):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(
        str(ord(char) - 55) if char.isalpha() else char
        for char in rearranged
    )
    return int(numeric) % 97 == 1


def custom_recognizers(config: dict[str, Any]) -> list[EntityRecognizer]:
    recognizers = []
    for spec in config["custom_recognizers"]:
        validator = None
        if spec["entity_type"] == "PAK_IBAN":
            validator = lambda value: valid_pakistan_iban(value, config)
        recognizers.append(
            ConfiguredRegexRecognizer(
                entity_type=spec["entity_type"],
                name=spec["name"],
                expression=spec["pattern"],
                presidio_api_score=spec["presidio_api_score"],
                context_expression=spec.get("context_pattern"),
                context_radius=spec.get("context_radius", 0),
                validator=validator,
            )
        )
    return recognizers


def make_analyzers(config: dict[str, Any]) -> tuple[AnalyzerEngine, AnalyzerEngine]:
    baseline = AnalyzerEngine()
    extended = AnalyzerEngine()
    for recognizer in custom_recognizers(config):
        extended.registry.add_recognizer(recognizer)
    return baseline, extended


def matching_types(
    analyzer: AnalyzerEngine, text: str, config: dict[str, Any], is_extended: bool
) -> tuple[set[str], list[dict[str, Any]]]:
    entities = list(TARGET_TYPES) if is_extended else ["PHONE_NUMBER"]
    results = analyzer.analyze(
        text=text,
        language=config["presidio_language"],
        entities=entities,
        score_threshold=config["score_threshold"],
    )
    detected = {
        result.entity_type
        for result in results
        if result.entity_type in TARGET_TYPES
    }
    spans = [
        {
            "entity_type": result.entity_type,
            "start": result.start,
            "end": result.end,
        }
        for result in results
        if result.entity_type in TARGET_TYPES
    ]
    return detected, spans


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    margin = (
        z
        * ((proportion * (1 - proportion) / total + z * z / (4 * total * total)) ** 0.5)
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def metric_row(
    model: str,
    subset: str,
    cases: list[dict[str, Any]],
    entity_type: str | None = None,
) -> dict[str, Any]:
    scored_type = entity_type or subset
    tp = fp = tn = fn = 0
    for case in cases:
        truth = case["expected_sensitive_type"] == scored_type
        detected = scored_type in case["predicted_types"]
        if truth and detected:
            tp += 1
        elif truth:
            fn += 1
        elif detected:
            fp += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    p_low, p_high = wilson(tp, tp + fp)
    r_low, r_high = wilson(tp, tp + fn)
    fpr_low, fpr_high = wilson(fp, fp + tn)
    return {
        "model": model,
        "subset": subset,
        "n_cases": len(cases),
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "precision": round(precision, 6),
        "precision_wilson_95_low": round(p_low, 6),
        "precision_wilson_95_high": round(p_high, 6),
        "recall": round(recall, 6),
        "recall_wilson_95_low": round(r_low, 6),
        "recall_wilson_95_high": round(r_high, 6),
        "f1": round(f1, 6),
        "false_positive_rate": round(fpr, 6),
        "fpr_wilson_95_low": round(fpr_low, 6),
        "fpr_wilson_95_high": round(fpr_high, 6),
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty results file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load_config() -> tuple[dict[str, Any], str]:
    raw = CONFIG_PATH.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    installed = version("presidio-analyzer")
    if installed != config["presidio_analyzer_version"]:
        raise RuntimeError(
            f"Frozen config requires presidio-analyzer "
            f"{config['presidio_analyzer_version']}, found {installed}"
        )
    return config, hashlib.sha256(raw).hexdigest()


def validate_external_rows(
    rows: list[dict[str, str]], config: dict[str, Any]
) -> None:
    if not rows:
        raise ValueError("External dataset has no cases.")
    missing = EXTERNAL_COLUMNS - set(rows[0])
    if missing:
        raise ValueError(f"External dataset is missing columns: {sorted(missing)}")

    identifiers = [row["test_case_id"] for row in rows]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("External dataset contains duplicate test_case_id values.")
    normalized_texts = [row["input_text"].strip().casefold() for row in rows]
    if len(normalized_texts) != len(set(normalized_texts)):
        raise ValueError("External dataset contains duplicate input_text values.")

    counts = Counter(row["expected_sensitive_type"] for row in rows)
    insufficient = {
        label: required
        for label, required in config["external_minimums"].items()
        if counts[label] < required
    }
    if insufficient:
        actual = {label: counts[label] for label in insufficient}
        raise ValueError(
            "Independent evaluation requires at least "
            f"{insufficient}; observed counts: {actual}"
        )

    for row in rows:
        if row["ground_truth"].lower() not in ("true", "false"):
            raise ValueError(f"Invalid ground_truth for {row['test_case_id']}")
        if row["expected_sensitive_type"] in TARGET_TYPES and row["ground_truth"].lower() != "true":
            raise ValueError(
                f"Positive PII label contradicts ground_truth: {row['test_case_id']}"
            )
        if row["expected_sensitive_type"] == "NONE" and row["ground_truth"].lower() != "false":
            raise ValueError(
                f"Negative PII label contradicts ground_truth: {row['test_case_id']}"
            )
        if row["synthetic"].lower() != "true":
            raise ValueError(f"Case is not marked synthetic: {row['test_case_id']}")
        if row["independent_author"].lower() != "true":
            raise ValueError(f"Case lacks independent author attestation: {row['test_case_id']}")
        if row["author_unexposed"].lower() != "true":
            raise ValueError(
                f"Case author was exposed to detector configuration: {row['test_case_id']}"
            )
        if row["annotator_reviewed"].lower() != "true":
            raise ValueError(f"Case lacks annotation review: {row['test_case_id']}")
        contains_urdu_script = re.search(r"[\u0600-\u06FF]", row["input_text"]) is not None
        if (row["language"].lower() == "urdu" or contains_urdu_script) and (
            row["urdu_reviewed"].lower() != "true"
        ):
            raise ValueError(f"Urdu case lacks native-speaker review: {row['test_case_id']}")


def evaluate(dataset_path: Path, mode: str) -> None:
    config, config_hash = load_config()
    with dataset_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if mode == "independent":
        validate_external_rows(rows, config)

    baseline, extended = make_analyzers(config)
    predictions: list[dict[str, Any]] = []
    result_cases: dict[str, list[dict[str, Any]]] = {
        "Presidio default": [],
        "Presidio + Pakistan recognizers": [],
    }

    for row in rows:
        if mode == "challenge":
            row.setdefault("expected_sensitive_type", "NONE")
        expected = row["expected_sensitive_type"]
        if expected not in TARGET_TYPES:
            expected = "NONE"
        for model, analyzer, is_extended in (
            ("Presidio default", baseline, False),
            ("Presidio + Pakistan recognizers", extended, True),
        ):
            detected, spans = matching_types(
                analyzer, row["input_text"], config, is_extended
            )
            case = {
                "test_case_id": row["test_case_id"],
                "category": row.get("category", ""),
                "language": row["language"],
                "expected_sensitive_type": expected,
                "predicted_types": detected,
                "predicted_spans": spans,
            }
            result_cases[model].append(case)
            correct_labels = detected.intersection(TARGET_TYPES)
            extra_labels = sorted(correct_labels - ({expected} if expected != "NONE" else set()))
            predictions.append({
                "model": model,
                "test_case_id": row["test_case_id"],
                "category": row.get("category", ""),
                "language": row["language"],
                "expected_sensitive_type": expected,
                "predicted_types": "|".join(sorted(detected)) if detected else "NONE",
                "extra_wrong_labels": "|".join(extra_labels) if extra_labels else "NONE",
                "outcome": (
                    "FN" if expected != "NONE" and expected not in detected else
                    "FP" if expected == "NONE" and detected else
                    "TP" if expected != "NONE" else "TN"
                ),
                "predicted_spans": json.dumps(spans, ensure_ascii=False),
            })

    metrics: list[dict[str, Any]] = []
    matrices: list[dict[str, Any]] = []
    for model, cases in result_cases.items():
        for entity_type in TARGET_TYPES:
            scored = metric_row(model, entity_type, cases)
            metrics.append(scored)
            matrices.append({key: scored[key] for key in ("model", "subset", "TP", "FP", "TN", "FN")})

        micro = {
            key: sum(row[key] for row in (
                metric_row(model, entity_type, cases) for entity_type in TARGET_TYPES
            ))
            for key in ("TP", "FP", "TN", "FN")
        }
        micro_case = {
            "model": model,
            "subset": "OVERALL_MICRO",
            "n_cases": len(cases),
            "TP": micro["TP"],
            "FP": micro["FP"],
            "TN": micro["TN"],
            "FN": micro["FN"],
        }
        tp, fp, tn, fn = (micro[key] for key in ("TP", "FP", "TN", "FN"))
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        fpr = fp / (fp + tn) if fp + tn else 0.0
        p_ci = wilson(tp, tp + fp)
        r_ci = wilson(tp, tp + fn)
        fpr_ci = wilson(fp, fp + tn)
        micro_case.update({
            "precision": round(p, 6),
            "precision_wilson_95_low": round(p_ci[0], 6),
            "precision_wilson_95_high": round(p_ci[1], 6),
            "recall": round(r, 6),
            "recall_wilson_95_low": round(r_ci[0], 6),
            "recall_wilson_95_high": round(r_ci[1], 6),
            "f1": round(f1, 6),
            "false_positive_rate": round(fpr, 6),
            "fpr_wilson_95_low": round(fpr_ci[0], 6),
            "fpr_wilson_95_high": round(fpr_ci[1], 6),
        })
        metrics.append(micro_case)
        matrices.append({
            key: micro_case[key]
            for key in ("model", "subset", "TP", "FP", "TN", "FN")
        })

        languages = sorted({case["language"] for case in cases})
        for language in languages:
            language_cases = [case for case in cases if case["language"] == language]
            for entity_type in TARGET_TYPES:
                language_metric = metric_row(
                    model,
                    f"language={language}|{entity_type}",
                    language_cases,
                    entity_type=entity_type,
                )
                metrics.append(language_metric)

    result_prefix = "challenge" if mode == "challenge" else "independent"
    write_csv(RESULTS / f"presidio_{result_prefix}_predictions.csv", predictions)
    write_csv(RESULTS / f"presidio_{result_prefix}_metrics.csv", metrics)
    write_csv(RESULTS / f"presidio_{result_prefix}_confusion.csv", matrices)

    metadata = {
        "mode": mode,
        "dataset_path": str(dataset_path),
        "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        "frozen_config_sha256": config_hash,
        "presidio_analyzer_version": version("presidio-analyzer"),
        "case_count": len(rows),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "interpretation": (
            "Exploratory in-house challenge set; not independent"
            if mode == "challenge"
            else "Independent synthetic challenge set; external authorship is self-attested"
        ),
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    metadata_path = RESULTS / f"presidio_{result_prefix}_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Evaluated all {len(rows)} cases in {dataset_path}")
    print(f"Wrote Presidio comparison outputs to {RESULTS}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=("challenge", "independent"),
        default="challenge",
        help="Use all existing in-house cases or validate an independent challenge set.",
    )
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATA)
    args = parser.parse_args()
    evaluate(args.dataset, args.mode)


if __name__ == "__main__":
    main()
