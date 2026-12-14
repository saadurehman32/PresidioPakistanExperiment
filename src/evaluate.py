"""Calculate exact-span precision, recall and F1 by category and language."""

import csv
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "prompts.csv"
RESULTS = ROOT / "results"
CATEGORIES = ("CNIC", "PHONE", "IBAN", "SECRET")


def load(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def score(detections: list[dict], prompts: list[dict], subset: str) -> dict:
    if subset == "ALL":
        selected = prompts
    elif subset == "Roman Urdu":
        selected = [row for row in prompts if row["language"] == subset]
    elif subset.startswith("Roman Urdu / "):
        category = subset.split(" / ", 1)[1]
        selected = [row for row in prompts if row["language"] == "Roman Urdu" and row["category"] == category]
    else:
        selected = [row for row in prompts if row["test_group"] == subset]
    ids = {row["id"] for row in selected}
    gold = {row["id"]: (int(row["gold_start"]), int(row["gold_end"])) for row in selected}
    found = defaultdict(list)
    for detection in detections:
        if detection["id"] in ids:
            found[detection["id"]].append((int(detection["start"]), int(detection["end"])))

    tp = sum(1 for prompt_id, span in gold.items() if span in found[prompt_id])
    fn = len(gold) - tp
    fp = sum(1 for prompt_id, spans in found.items() for span in spans if span != gold[prompt_id])
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "subset": subset,
        "prompts": len(selected),
        "gold_items": len(gold),
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def main() -> None:
    prompts = load(DATA)
    rows = []
    subsets = [*CATEGORIES, "Roman Urdu", *(f"Roman Urdu / {category}" for category in CATEGORIES), "ALL"]
    for configuration in ("baseline", "extended"):
        detections = load(RESULTS / f"{configuration}_results.csv")
        for subset in subsets:
            row = score(detections, prompts, subset)
            rows.append({"configuration": configuration, **row})
    path = RESULTS / "metrics.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(
            f"{row['configuration']:8} {row['subset']:10} "
            f"P={row['precision']:.2%} R={row['recall']:.2%} "
            f"F1={row['f1']:.2%} TP={row['TP']} FP={row['FP']} FN={row['FN']}"
        )


if __name__ == "__main__":
    main()
