# Presidio Pakistan pilot experiment

This folder contains a reproducible pilot using synthetic strings only.

## Run it

From PowerShell in this folder, run:

```powershell
.\env\Scripts\Activate.ps1
python .\src\build_dataset.py
python .\test_presidio.py
python .\src\run_experiment.py
python .\src\evaluate.py
python .\src\write_report.py
```

The completed run produced exact-span detections in `results/baseline_results.csv` and `results/extended_results.csv`, metrics in `results/metrics.csv`, and a paper-ready summary in `report/experiment_notes.md`.

`env` is the isolated Python virtual environment created during setup. Create it again with `python -m venv env` and install `requirements.txt` if it is missing. The English spaCy model is installed separately with `python -m spacy download en_core_web_lg`.

## Dataset design

`dataset/prompts.csv` has 50 rows: 10 each in the CNIC, PHONE, IBAN, and SECRET primary groups, plus 10 mixed Roman-Urdu prompts. Each row has one inserted artificial target and exact character offsets. Each prompt also contains an ordinary ticket reference as a negative control. The format-shaped values are not validated identifiers and must not be used as real credentials or personal information.

## Scoring

The evaluator credits only exact start/end span matches. Any emitted span that does not exactly match the target counts as a false positive; missed targets count as false negatives. This strict scoring makes partial numeric matches visible in the precision results.
