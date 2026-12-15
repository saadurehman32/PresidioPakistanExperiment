# Improved synthetic Pakistani PII and corporate confidentiality pilot

This independent experiment preserves the original baseline and extended files unchanged.

## Run

```powershell
& ".\env\Scripts\python.exe" ".\improved_experiment\src\generate_dataset.py"
& ".\env\Scripts\python.exe" ".\improved_experiment\src\detect_and_evaluate.py"
```

The data generator uses fixed seed `20260715`. It creates `data/improved_test_cases.csv` with development, validation, and final-test splits. The evaluator only scores rows with `split=final_test`; its first successful run occurred after the rules and configuration were frozen.

## Outputs

- `data/improved_test_cases.csv`: synthetic test cases
- `data/frozen_config.txt`: frozen binary detection policy
- `results/final_predictions.csv`: per-case predictions
- `results/final_metrics.csv`: overall, category, and language metrics
- `results/final_failure_cases.csv`: false positives and false negatives
- `report/methodology.md`: IEEE-style method
- `report/results_and_discussion.md`: IEEE-style results and limitations

## Detection scope

CNIC detection recognizes 13-digit dash, continuous, or space formats. It is format recognition, not identity verification.

IBAN detection requires a Pakistani 24-character PK format, character format validity, and MOD-97 result 1. Invalid checksums, incorrect country codes, and malformed lengths are negatives.

Phone detection is format recognition for +92, 0092, and local 03XX Pakistani forms. It does not verify whether a number belongs to a person or whether it is currently assigned.

Pattern-secret detection recognizes synthetic credential formats only. Corporate confidentiality is evaluated separately using a context keyword heuristic and must not be described as arbitrary corporate-information classification.

All strings and organizations are fictional. No real credentials or personal or financial records are used.
