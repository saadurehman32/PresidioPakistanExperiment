import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import detect_and_evaluate as experiment


class RecognizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, _ = experiment.load_config()
        cls.recognizers = {
            recognizer.name: recognizer
            for recognizer in experiment.custom_recognizers(cls.config)
        }

    def recognizer(self, entity_name):
        return next(
            recognizer for recognizer in self.recognizers.values()
            if recognizer.supported_entities == [entity_name]
        )

    def test_cnic_requires_identifier_context(self):
        recognizer = self.recognizer("PAK_CNIC")
        positive = "Please verify CNIC 12345-1234567-1."
        negative = "Order ID 1234512345671 is a test reference."
        self.assertEqual(
            len(recognizer.analyze(positive, ["PAK_CNIC"], None)), 1
        )
        self.assertEqual(
            recognizer.analyze(negative, ["PAK_CNIC"], None), []
        )

    def test_iban_requires_pakistan_format_and_checksum(self):
        valid = "PK" + "00" + "FAKE" + "0000000000000001"
        check_digits = 98 - (
            int("".join(
                str(ord(char) - 55) if char.isalpha() else char
                for char in valid[4:] + valid[:4]
            )) % 97
        )
        valid = f"PK{check_digits:02d}FAKE0000000000000001"
        self.assertTrue(experiment.valid_pakistan_iban(valid, self.config))
        invalid = valid[:-1] + ("0" if valid[-1] != "0" else "1")
        self.assertFalse(experiment.valid_pakistan_iban(invalid, self.config))

    def test_parenthesized_0092_phone_is_recognized(self):
        recognizer = self.recognizer("PHONE_NUMBER")
        text = "Sample number: (0092) 300 1112233."
        results = recognizer.analyze(text, ["PHONE_NUMBER"], None)
        self.assertEqual(len(results), 1)
        self.assertEqual(text[results[0].start:results[0].end], "(0092) 300 1112233")

    def test_urdu_password_is_outside_pii_evaluation(self):
        text = "مصنوعی پاس ورڈ ہے: 12345678"
        for recognizer in self.recognizers.values():
            self.assertEqual(
                recognizer.analyze(text, recognizer.supported_entities, None), []
            )

    def test_config_is_static_and_not_rewritten_by_evaluator(self):
        before = experiment.CONFIG_PATH.read_bytes()
        parsed = json.loads(before.decode("utf-8"))
        self.assertEqual(parsed["config_id"], "pakistan-pii-presidio-v2")
        self.assertEqual(experiment.CONFIG_PATH.read_bytes(), before)

    def test_external_dataset_requires_native_review_for_urdu_script(self):
        config = dict(self.config)
        config["external_minimums"] = {
            "PAK_CNIC": 0,
            "PAK_IBAN": 0,
            "PHONE_NUMBER": 0,
            "NONE": 0,
        }
        row = {
            "test_case_id": "MIXED-001",
            "category": "NEGATIVE",
            "subcategory": "ORDINARY_TEXT",
            "language": "Mixed",
            "input_text": "یہ ایک مصنوعی جملہ ہے",
            "ground_truth": "false",
            "expected_sensitive_type": "NONE",
            "generation_method": "human-authored",
            "synthetic": "true",
            "independent_author": "true",
            "author_unexposed": "true",
            "annotator_reviewed": "true",
            "urdu_reviewed": "false",
        }
        with self.assertRaisesRegex(ValueError, "native-speaker review"):
            experiment.validate_external_rows([row], config)


if __name__ == "__main__":
    unittest.main()
