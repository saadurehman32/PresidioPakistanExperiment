"""Write compact reproducibility notes and a confusion-count summary."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
REPORT = ROOT / "report"


def main() -> None:
    with (RESULTS / "metrics.csv").open(newline="", encoding="utf-8") as handle:
        metrics = list(csv.DictReader(handle))
    confusion = [
        {key: row[key] for key in ("configuration", "subset", "TP", "FP", "FN")}
        for row in metrics
    ]
    with (RESULTS / "confusion_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(confusion[0].keys()))
        writer.writeheader()
        writer.writerows(confusion)

    by_key = {(row["configuration"], row["subset"]): row for row in metrics}
    report = [
        "# Presidio Pakistan pilot experiment",
        "",
        "## Reproducibility",
        "",
        "- Dataset: 50 deterministic, artificial prompts; 10 examples in each primary entity group (CNIC, PHONE, IBAN, SECRET) plus 10 Roman-Urdu prompts distributed across those entities.",
        "- Annotation: one inserted target span per prompt, stored as exact character offsets in `dataset/prompts.csv`.",
        "- Negative controls: each prompt also contains an ordinary ticket reference number (`Reference ...`). Predictions not exactly matching the annotated target count as false positives.",
        "- Baseline: Presidio default recognizers with English spaCy model `en_core_web_lg`.",
        "- Extended: baseline plus custom regex recognizers for Pakistani CNIC-shaped identifiers, Pakistani IBAN-shaped strings, synthetic secrets, and Pakistani phone formatting.",
        "- Exact-span scoring: a target is a true positive only when both character offsets match exactly. Every other emitted detection is counted as a false positive; an unmatched gold target is a false negative.",
        "- Versions: presidio-analyzer 2.2.366; spaCy 3.8.21; en_core_web_lg 3.8.0; pandas 3.1.2; scikit-learn 1.9.1; Python 3.11.9.",
        "",
        "## Results",
        "",
        "| Entity / subset | Baseline precision | Baseline recall | Baseline F1 | Extended precision | Extended recall | Extended F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    subsets = ["CNIC", "PHONE", "IBAN", "SECRET", "Roman Urdu", "Roman Urdu / CNIC", "Roman Urdu / PHONE", "Roman Urdu / IBAN", "Roman Urdu / SECRET", "ALL"]
    for subset in subsets:
        b = by_key[("baseline", subset)]
        e = by_key[("extended", subset)]
        report.append(
            f"| {subset} | {float(b['precision']):.1%} | {float(b['recall']):.1%} | {float(b['f1']):.1%} | "
            f"{float(e['precision']):.1%} | {float(e['recall']):.1%} | {float(e['f1']):.1%} |"
        )
    report += [
        "",
        "## Interpretation and limitations",
        "",
        "On this small synthetic pilot, the baseline achieved 36% exact-span recall overall, while the extended configuration achieved 98%. The extension raised recall for CNIC-shaped strings from 30% to 100%, IBAN-shaped strings from 0% to 100%, and the Roman-Urdu subset from 30% to 100%. Overall exact-span precision remained low (9.3% baseline; 21.7% extended), largely because built-in recognizers also flagged ordinary ticket references and partial numeric substrings. These results show a measurable benefit from the added patterns on this constructed dataset, alongside substantial false-positive behavior.",
        "",
        "This is a pilot evaluation, not a benchmark of real conversations or proof of production protection. There are only 10 items per primary group and 10 Roman-Urdu items. Roman Urdu is evaluated as context around other entities, not as an entity type. Regex matches indicate a format-shaped string, not that a CNIC, phone, IBAN, or credential is valid. The IBAN strings do not undergo checksum validation. Default and extended configurations use the same English NLP model; the comparison is limited to the included synthetic examples.",
        "",
        "## Draft IEEE methodology text",
        "",
        "A small-scale pilot evaluated Microsoft Presidio on 50 artificially generated prompts containing CNIC-shaped identifiers, Pakistani phone-number formats, Pakistani IBAN-shaped strings, and dummy code secrets. Ten prompts formed each primary entity group, and a further ten prompts contained those entity types in Roman-Urdu contexts. One target span per prompt was manually specified through deterministic synthetic construction and stored with exact character offsets. The default analyzer was compared with an extended analyzer that added pattern-based recognizers for the selected Pakistani formats and dummy secrets. Precision, recall, and F1 were calculated using exact span matching; unmatched predictions were counted as false positives. No real personal, financial, or credential data were used.",
        "",
        "Do not generalize these measurements beyond this synthetic pilot. The low precision and synthetic-only design should be stated alongside any results table.",
        "",
    ]
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "experiment_notes.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {RESULTS / 'confusion_summary.csv'}")
    print(f"Wrote {REPORT / 'experiment_notes.md'}")


if __name__ == "__main__":
    main()
