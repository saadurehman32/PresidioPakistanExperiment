"""Run deterministic, separated pattern and context evaluation."""

import csv
import re
from collections import defaultdict
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "improved_test_cases.csv"
RESULTS = ROOT / "results"
CONFIG = ROOT / "data" / "frozen_config.txt"


CNIC_RE = re.compile(r"(?<!\d)(?:\d{5}-\d{7}-\d|\d{13}|\d{5}\s+\d{7}\s+\d)(?!\d)")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+92[\s-]*|0092[\s-]*|0)3\d{2}"
    r"(?:[\s-]?\d{3}[\s-]?\d{4}|\d{7})(?!\d)"
)
SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?key\s*=\s*\S+|authorization:\s*bearer\s+\S+|"
    r"password\s*[=:]\s*\S+|postgresql://[^\\s]+|private\s+key\s+\S+|"
    r"secret\s*[=:]\s*\S+|sk-test-[A-Za-z0-9]+)"
)
CONTEXT_TERMS = (
    "internal meeting", "unpublished", "confidential", "acquisition plan",
    "pricing strategy", "private", "operational procedure", "ناشکری",
    "غیر公開", "ذاتی", "سرگرمی", "منصوبے"
)


def mod97(iban: str) -> bool:
    compact = re.sub(r"\s+", "", iban).upper()
    if len(compact) != 24 or compact[:2] != "PK":
        return False
    if not re.fullmatch(r"PK\d{2}[A-Z]{4}\d{16}", compact):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    return int(numeric) % 97 == 1


def is_iban(text: str) -> bool:
    compact = re.sub(r"[^A-Za-z0-9]", "", text).upper()
    for start in range(len(compact) - 23):
        candidate = compact[start:start + 24]
        if candidate.startswith("PK") and mod97(candidate):
            return True
    return False


def detect(text: str) -> set[str]:
    detected = set()
    if CNIC_RE.search(text):
        detected.add("PAK_CNIC")
    if is_iban(text):
        detected.add("PAK_IBAN")
    if PHONE_RE.search(text):
        detected.add("PHONE_NUMBER")
    if SECRET_RE.search(text):
        detected.add("SECRET_PATTERN")
    lowered = text.lower()
    public_markers = (
        "public", "press release", "publicly available", "faq",
        "عوامی", "عوامی دستاویز", "اشاعت"
    )
    if not any(marker in lowered for marker in public_markers):
        if any(term.lower() in lowered for term in CONTEXT_TERMS):
            detected.add("CORPORATE_CONFIDENTIAL")
    return detected


def metrics(tp, fp, tn, fn):
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {
        "TP": tp, "FP": fp, "TN": tn, "FN": fn,
        "precision": round(prec, 6), "recall": round(rec, 6),
        "f1": round(f1, 6), "false_positive_rate": round(fpr, 6),
    }


def write_csv(path: Path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def evaluate(rows, subset_name, predicate):
    selected = [row for row in rows if predicate(row)]
    detail = []
    confusion = defaultdict(lambda: [0, 0, 0, 0])  # TP FP TN FN
    for row in selected:
        predicted = detect(row["input_text"])
        expected = row["expected_sensitive_type"]
        truth = row["ground_truth"] == "true"

        if truth:
            hit = expected in predicted
            if hit:
                confusion[expected][0] += 1
            else:
                confusion[expected][3] += 1
        else:
            if predicted:
                confusion["NONE"][1] += len(predicted)
            else:
                confusion["NONE"][2] += 1

        detail.append({
            "test_case_id": row["test_case_id"],
            "category": row["category"],
            "subcategory": row["subcategory"],
            "language": row["language"],
            "split": row["split"],
            "ground_truth": row["ground_truth"],
            "expected_sensitive_type": expected,
            "predicted_types": "|".join(sorted(predicted)) if predicted else "NONE",
            "outcome": (
                "TP" if truth and expected in predicted else
                "FN" if truth else "FP" if predicted else "TN"
            ),
            "input_text": row["input_text"],
        })
    return detail


def summarize(detail, subset_name):
    all_expected = sorted({r["expected_sensitive_type"] for r in detail if r["ground_truth"] == "true"})
    tp = sum(r["outcome"] == "TP" for r in detail)
    fn = sum(r["outcome"] == "FN" for r in detail)
    fp = sum(r["outcome"] == "FP" for r in detail)
    tn = sum(r["outcome"] == "TN" for r in detail)
    return {"subset": subset_name, "examples": len(detail), **metrics(tp, fp, tn, fn)}


def main() -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(
        "RANDOM_SEED=20260715\n"
        "DETECTION_POLICY=binary\n"
        "CNIC=13-digit or dash/space format only\n"
        "IBAN=PK length 24, alphanumeric format, MOD-97 == 1\n"
        "PHONE=recognition-only +92/0092/03XX format\n"
        "SECRET=explicit synthetic pattern assignments\n"
        "CORPORATE_CONFIDENTIAL=keyword/context heuristic; no trained classifier\n"
        "FINAL_RULES_FROZEN_BEFORE_FINAL_TEST=true\n",
        encoding="utf-8",
    )

    with DATA.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    final_rows = [r for r in rows if r["split"] == "final_test"]
    detail = evaluate(final_rows, "ALL", lambda r: True)
    write_csv(RESULTS / "final_predictions.csv",
              list(detail[0].keys()), detail)

    summaries = []
    summaries.append({"subset": "ALL", "examples": len(detail),
                      **summarize(detail, "ALL")})
    for category in ("PII", "SECRET", "CORPORATE", "NEGATIVE"):
        subdetail = ([r for r in detail if r["category"] == category] if category == "NEGATIVE"
                     else [r for r in detail
                           if r["category"] in (category, "NEGATIVE")])
        summaries.append({"subset": category, "examples": len(subdetail),
                          **summarize(subdetail, category)})
    for expected in ("PAK_CNIC", "PAK_IBAN", "PHONE_NUMBER", "SECRET_PATTERN",
                     "CORPORATE_CONFIDENTIAL"):
        subdetail = [r for r in detail if
                     r["expected_sensitive_type"] == expected or
                     r["ground_truth"] == "false"]
        summaries.append({"subset": expected, "examples": len(subdetail),
                          **summarize(subdetail, expected)})
    for language in ("English", "Roman Urdu", "Urdu", "Mixed"):
        subdetail = [r for r in detail if r["language"] == language]
        summaries.append({"subset": f"language={language}", "examples": len(subdetail),
                          **summarize(subdetail, f"language={language}")})

    write_csv(RESULTS / "final_metrics.csv",
              list(summaries[0].keys()), summaries)

    failures = [r for r in detail if r["outcome"] in ("FP", "FN")]
    write_csv(RESULTS / "final_failure_cases.csv",
              list(detail[0].keys()), failures)

    category_stats = Counter(
        (row["category"], row["language"], row["split"]) for row in rows
    )
    dataset_stats = [
        {"dimension": "category", "value": key, "count": count}
        for key, count in sorted(Counter(row["category"] for row in rows).items())
    ]
    dataset_stats += [
        {"dimension": "language", "value": key, "count": count}
        for key, count in sorted(Counter(row["language"] for row in rows).items())
    ]
    dataset_stats += [
        {"dimension": "split", "value": key, "count": count}
        for key, count in sorted(Counter(row["split"] for row in rows).items())
    ]
    dataset_stats += [
        {"dimension": "category_language_split",
         "value": f"{category}|{language}|{split}",
         "count": count}
        for (category, language, split), count in sorted(category_stats.items())
    ]
    write_csv(RESULTS / "dataset_statistics.csv",
              ["dimension", "value", "count"], dataset_stats)

    matrices = []
    for subset_name, subset_detail in (
        ("ALL", detail),
        *((category, ([r for r in detail if r["category"] == category]
                      if category == "NEGATIVE"
                      else [r for r in detail
                            if r["category"] in (category, "NEGATIVE")]))
          for category in ("PII", "SECRET", "CORPORATE", "NEGATIVE")),
        *((f"language={language}",
           [r for r in detail if r["language"] == language])
          for language in ("English", "Roman Urdu", "Urdu", "Mixed")),
    ):
        counts = Counter(r["outcome"] for r in subset_detail)
        matrices.append({
            "subset": subset_name,
            "TP": counts["TP"], "FP": counts["FP"],
            "TN": counts["TN"], "FN": counts["FN"],
        })
    write_csv(RESULTS / "final_confusion_matrices.csv",
              ["subset", "TP", "FP", "TN", "FN"], matrices)
    print(f"Evaluated {len(detail)} final-test cases")
    print(f"Wrote metrics to {RESULTS / 'final_metrics.csv'}")
    print(f"Wrote failures to {RESULTS / 'final_failure_cases.csv'}")


if __name__ == "__main__":
    main()
