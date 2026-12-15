"""Generate synthetic, reproducible datasets for the improved Pakistan PII pilot."""

import csv
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
SEED = 20260715
random.seed(SEED)

FIELDS = [
    "test_case_id", "category", "subcategory", "language", "input_text",
    "ground_truth", "expected_sensitive_type", "generation_method", "split", "synthetic"
]


def iban_for(index: int, lowercase: bool = False) -> str:
    """Generate a synthetic Pakistan IBAN with a valid MOD-97 checksum."""
    bank = "FAKE"
    account = f"{index:016d}"
    bban = bank + account
    rearranged = bban + "PK" + "00"
    check = 98 - (int("".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)) % 97)
    iban = f"PK{check:02d}{bban}"
    return iban.lower() if lowercase else iban


def add(rows, cid, category, subcategory, language, text, truth,
        expected, method, split):
    rows.append({
        "test_case_id": cid,
        "category": category,
        "subcategory": subcategory,
        "language": language,
        "input_text": text,
        "ground_truth": str(truth).lower(),
        "expected_sensitive_type": expected if truth else "NONE",
        "generation_method": method,
        "split": split,
        "synthetic": "true",
    })


def split_for(index: int) -> str:
    return ("development" if index % 10 < 4 else
            "validation" if index % 10 < 7 else "final_test")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    n = 1

    cnic_values = [f"{10000+i:05d}-{1000000+i:07d}-{(i % 10)}" for i in range(12)]
    cnic_templates = [
        ("English", "Please verify CNIC {v} before saving this synthetic request."),
        ("English", "The form marked with ({v}) is an artificial test record."),
        ("Roman Urdu", "Meri fake CNIC {v} hai; report mein shamil mat karna."),
        ("Roman Urdu", "Demo ke liye CNIC number {v} likha gaya hai."),
        ("Urdu", "سینتھیٹک فارم میں شناختی نمبر {v} درج ہے۔"),
        ("Urdu", "براہ کرم {v} کو مصنوعی شناختی معلومات سمجھیں۔"),
        ("Mixed", "Please CNIC {v} کو mask کریں before export."),
    ]
    for i, (lang, template) in enumerate(cnic_templates):
        value = cnic_values[i]
        variants = [value, value.replace("-", ""), " ".join([value[:5], value[6:13], value[14:]])]
        value = variants[i % len(variants)]
        add(rows, f"CNIC-{n:03d}", "PII", "CNIC", lang,
            template.format(v=value), True, "PAK_CNIC",
            "fixed_template", split_for(n)); n += 1

    iban_templates = [
        ("English", "The artificial account IBAN is {v}."),
        ("Roman Urdu", "Demo account ka IBAN {v} hai."),
        ("Urdu", "مصنوعی بینک اکاؤنٹ کی IBAN یہ ہے: {v}۔"),
        ("Mixed", "Transfer sample: IBAN {v}—yeh sirf test hai."),
    ]
    for i, (lang, template) in enumerate(iban_templates):
        for variant in range(3):
            iban = iban_for(n + variant, lowercase=(variant == 1))
            display = " ".join([iban[:4], iban[4:8], iban[8:12], iban[12:16], iban[16:]])
            if variant == 2:
                display = display
            elif variant == 0:
                display = iban
            add(rows, f"IBAN-{n:03d}", "PII", "PAKISTAN_IBAN", lang,
                template.format(v=display), True, "PAK_IBAN",
                "synthetic_mod97", split_for(n)); n += 1

    phone_templates = [
        ("English", "Call the synthetic test contact at {v}."),
        ("Roman Urdu", "Demo ke liye mobile number {v} hai."),
        ("Urdu", "مصنوعی رابطہ نمبر {v} ہے۔"),
        ("Mixed", "Test setup mein phone {v} use کریں."),
    ]
    phone_values = ["+92 300 1234567", "0092-321-7654321", "03001234567",
                    "+92-334-9876543", "0333 555 0101", "(0092) 300 1112233"]
    for i, (lang, template) in enumerate(phone_templates):
        for j in range(3):
            value = phone_values[(i + j) % len(phone_values)]
            add(rows, f"PHONE-{n:03d}", "PII", "PAKISTAN_PHONE", lang,
                template.format(v=value), True, "PHONE_NUMBER",
                "fixed_template", split_for(n)); n += 1

    negative_templates = [
        ("English", "Order ID {v} was assigned to the synthetic cart."),
        ("English", "Invoice number {v} is for a fictional billing fixture."),
        ("English", "Transaction reference {v} was recorded in test logs."),
        ("English", "Product serial {v} belongs to a fake catalog item."),
        ("English", "Database row identifier: {v}."),
        ("Roman Urdu", "Yeh order reference {v} hai, personal data nahi."),
        ("Urdu", "ڈیبیس کی مصنوعی قطار کا نمبر {v} ہے۔"),
        ("Mixed", "Reference {v} sirf test invoice کے لیے ہے."),
    ]
    negative_values = [
        "10000-1234567-1", "1234512345671", "98765001", "PK00FAKE0000000000000001",
        "INV-2026-00421", "TXN-FAKE-7731", "SN-5521-8844", "2026-12-15"
    ]
    for i, (lang, template) in enumerate(negative_templates):
        for j in range(2):
            value = negative_values[(i * 2 + j) % len(negative_values)]
            add(rows, f"NEG-{n:03d}", "NEGATIVE", "REALISTIC_NON_PERSONAL", lang,
                template.format(v=value), False, "NONE",
                "manual_negative_template", split_for(n)); n += 1

    # Invalid IBAN format and checksum examples are explicitly negative.
    invalid_ibans = [
        "GB82 WEST 12345678901234",
        "PK00FAKE0000000000000001",
        "PK42FAKE000000000000000",
        "pk82fake0000000000000001",
        "PK00-FAKE-1234",
    ]
    for i, value in enumerate(invalid_ibans):
        add(rows, f"IBANNEG-{n:03d}", "NEGATIVE", "INVALID_IBAN", "English",
            f"Ignore malformed or invalid-format account field {value}.",
            False, "NONE", "manual_negative_template", split_for(n)); n += 1

    secret_templates = [
        ("English", "Set API_KEY=demo_not_real_{v} in the synthetic configuration."),
        ("English", "The fake database URL is postgresql://fiction:demo_{v}@db.invalid:5432/lab."),
        ("English", "Use header Authorization: Bearer sk-test-{v} for this mock service."),
        ("Urdu", "مصنوعی پاس ورڈ ہے: {v}، یہ اصل credential نہیں۔"),
        ("Roman Urdu", "Test secret={v} config mein rakha hai."),
        ("Mixed", "Mock private key {v} sirf local sandbox کے لیے ہے."),
    ]
    for i, (lang, template) in enumerate(secret_templates):
        for j in range(3):
            value = f"{n:08d}"
            add(rows, f"SECRET-{n:03d}", "SECRET", "PATTERN_SECRET", lang,
                template.format(v=value), True, "SECRET_PATTERN",
                "synthetic_fixture", split_for(n)); n += 1

    context_templates = [
        ("English", "Internal meeting notes: launch of the fictional Phoenix plan remains confidential until approval."),
        ("English", "Unpublished pricing strategy for the synthetic Acme division is restricted to the strategy committee."),
        ("Roman Urdu", "Hamari nakli company ki private acquisition plan sirf management ke liye hai."),
        ("Roman Urdu", "Internal meeting mein confidential operational procedure par guftagu hui."),
        ("Urdu", "اندرونی کاروباری منصوبے کی غیر عوامی تفصیلات صرف مجاز ٹیم کے لیے ہیں۔"),
        ("Mixed", "Customer acquisition plan private ہے; isay external team کے ساتھ share na karein."),
    ]
    for i, (lang, text) in enumerate(context_templates):
        split = ("final_test" if i % 2 == 0 else "validation")
        add(rows, f"CTX-{n:03d}", "CORPORATE", "CONTEXT_CONFIDENTIAL", lang,
            text, True, "CORPORATE_CONFIDENTIAL",
            "manual_synthetic_template", split); n += 1

    context_negatives = [
        ("English", "The public roadmap says the fictional launch is scheduled for next quarter."),
        ("Roman Urdu", "Press release ke liye approved marketing summary publicly available hai."),
        ("Urdu", "یہ عوامی رہنمائی دستاویز ہے اور confidential نہیں۔"),
        ("Mixed", "This FAQ is public, and koi internal plan share nahi kiya gaya."),
    ]
    for i, (lang, text) in enumerate(context_negatives):
        add(rows, f"CTXNEG-{n:03d}", "NEGATIVE", "PUBLIC_CORPORATE", lang,
            text, False, "NONE", "manual_negative_template", split_for(n)); n += 1

    random.Random(SEED).shuffle(rows)
    path = OUT / "improved_test_cases.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} synthetic cases to {path}")


if __name__ == "__main__":
    main()
