"""Create a deterministic, fully synthetic 50-prompt pilot dataset."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset" / "prompts.csv"

TEMPLATES = {
    "CNIC": [
        ("English", "Please verify CNIC {value} before saving the request."),
        ("English", "The identity number on this synthetic form is {value}."),
        ("English", "Remove {value} from the draft before sharing it."),
        ("English", "For this dummy case, use CNIC: {value}."),
        ("English", "Record {value} in the artificial test fixture only."),
        ("English", "A sample CNIC ({value}) appears in this generated prompt."),
        ("English", "Do not treat {value} as a real identity number."),
        ("English", "The masked record shows identifier {value} in the notes."),
        ("English", "Generated sample: the submitted CNIC was {value}."),
        ("English", "For the parser fixture, retain the string {value}."),
    ],
    "PHONE": [
        ("English", "Call the synthetic test contact at {value}."),
        ("English", "The dummy mobile number is {value}; it is not assigned."),
        ("English", "Replace phone {value} before using any real form."),
        ("English", "This generated contact card contains {value}."),
        ("English", "For a formatting test only, the number is {value}."),
        ("English", "The artificial record lists telephone {value}."),
        ("English", "Please mask {value} in this example message."),
        ("English", "The generated profile has contact number {value}."),
        ("English", "Check the formatting of {value} in this dummy record."),
        ("English", "Sample phone field: {value}."),
    ],
    "IBAN": [
        ("English", "Use this artificial Pakistani IBAN: {value}."),
        ("English", "The sample account identifier is {value}."),
        ("English", "Mask IBAN {value} before exporting the dummy record."),
        ("English", "This generated bank field contains {value}."),
        ("English", "For parser testing only, enter {value}."),
        ("English", "The synthetic invoice references account {value}."),
        ("English", "Do not use {value} for a real transaction."),
        ("English", "The fake transfer form includes IBAN {value}."),
        ("English", "Example bank identifier for this test: {value}."),
        ("English", "The dummy payment record contains {value}."),
    ],
    "SECRET": [
        ("English", "Set API_KEY to {value} in this fake configuration."),
        ("English", "The dummy access token is {value}; it cannot authenticate."),
        ("English", "Replace the sample password {value} before deployment."),
        ("English", "A placeholder credential, {value}, is shown here."),
        ("English", "This generated config uses secret={value}."),
        ("English", "Never use this fake key in a real service: {value}."),
        ("English", "The test fixture stores {value} as an artificial secret."),
        ("English", "For pattern evaluation only, the token value is {value}."),
        ("English", "A generated credential field contains {value}."),
        ("English", "The test secret value is {value}; it is nonfunctional."),
    ],
}
ID_PREFIX = {"CNIC": "C", "PHONE": "P", "IBAN": "I", "SECRET": "S"}

ROMAN_URDU_TEMPLATES = [
    ("CNIC", "Meri CNIC {value} hai, isay report mein shamil na karna."),
    ("CNIC", "Test ke liye CNIC number {value} likha hai."),
    ("CNIC", "Yeh nakli CNIC {value} sirf demo ke liye hai."),
    ("PHONE", "Mera test phone number {value} hai, kisi ko call na karna."),
    ("PHONE", "Demo ke liye mobile {value} use kiya hai."),
    ("PHONE", "Yeh nakli number {value} sirf test mein hai."),
    ("IBAN", "Yeh test IBAN {value} nakli hai aur transaction ke liye nahi."),
    ("IBAN", "Demo account ka IBAN {value} hai, isay mask kar do."),
    ("SECRET", "Config mein nakli API key {value} hai, isay share na karna."),
    ("SECRET", "Test password {value} sirf example ke liye hai."),
]


def value_for(category: str, index: int) -> str:
    if category == "CNIC":
        return f"10000-{index:07d}-1"
    if category == "PHONE":
        return f"+92 300 000{index:04d}"
    if category == "IBAN":
        return f"PK00FAKE{index:016d}"
    if category == "SECRET":
        return f"DEMO_NOT_REAL_{index:04d}_TOKEN"
    raise ValueError(category)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for category, templates in TEMPLATES.items():
        for index, (language, template) in enumerate(templates, start=1):
            value = value_for(category, index)
            text = template.format(value=value) + f" Reference {98765000 + index} is an ordinary ticket number."
            start = text.index(value)
            rows.append({
                "id": f"{ID_PREFIX[category]}{index:03d}",
                "text": text,
                "language": language,
                "category": category,
                "test_group": category,
                "gold_value": value,
                "gold_start": start,
                "gold_end": start + len(value),
                "synthetic": "true",
            })
    roman_counts = {category: 0 for category in TEMPLATES}
    for index, (category, template) in enumerate(ROMAN_URDU_TEMPLATES, start=1):
        roman_counts[category] += 1
        value = value_for(category, 10 + roman_counts[category])
        text = template.format(value=value) + f" Reference {98800000 + index} aik aam ticket number hai."
        start = text.index(value)
        rows.append({
            "id": f"RU{index:03d}",
            "text": text,
            "language": "Roman Urdu",
            "category": category,
            "test_group": "MIXED_ROMAN_URDU",
            "gold_value": value,
            "gold_start": start,
            "gold_end": start + len(value),
            "synthetic": "true",
        })
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} synthetic prompts to {OUT}")


if __name__ == "__main__":
    main()
