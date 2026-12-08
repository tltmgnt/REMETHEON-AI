import unittest

from mathos.research.topos_benchmark import (
    SCHEMA, evaluate_case, summarize, validate_case,
)


def case():
    return {
        "schema": SCHEMA,
        "case_id": "finite-prime-count-001",
        "claim": "There are four primes below ten.",
        "domain": "number_theory",
        "expected_status": "supported",
        "expected_counterexamples": [],
        "label_notes": "Finite claim; no generalization beyond n=10.",
        "label_status": "reviewed",
        "native_verification_required": True,
    }


def result():
    return {
        "case_id": "finite-prime-count-001",
        "research_disposition": "supported",
        "confidence": "moderate",
        "counterexamples": [],
        "assurance": "agent_analysis_only",
        "native_verification_required": True,
    }


class ToposBenchmarkTests(unittest.TestCase):
    def test_validates_and_evaluates_labelled_case(self):
        item = evaluate_case(validate_case(case()), result())
        self.assertTrue(item["disposition_match"])
        self.assertIsNone(item["counterexample_recall"])
        summary = summarize([item])
        self.assertEqual(summary["case_count"], 1)
        self.assertEqual(summary["disposition_agreement_rate"], 1.0)
        self.assertEqual(summary["interpretation"],
                         "smoke_acceptance_only_not_validated_accuracy")

    def test_exact_normalized_counterexample_matching(self):
        labelled = case()
        labelled["expected_counterexamples"] = ["x = 0 violates the condition"]
        actual = result()
        actual["counterexamples"] = ["  X = 0   violates the condition "]
        item = evaluate_case(labelled, actual)
        self.assertEqual(item["counterexample_recall"], 1.0)

    def test_rejects_case_result_identity_mismatch(self):
        actual = result()
        actual["case_id"] = "different"
        with self.assertRaises(ValueError):
            evaluate_case(case(), actual)

    def test_rejects_assurance_upgrade(self):
        actual = result()
        actual["assurance"] = "formally_verified"
        with self.assertRaises(ValueError):
            evaluate_case(case(), actual)

    def test_rejects_unlabelled_or_empty_aggregate(self):
        with self.assertRaises(ValueError):
            validate_case({**case(), "expected_status": "probably_true"})
        with self.assertRaises(ValueError):
            summarize([])

    def test_draft_case_cannot_be_scored_as_ground_truth(self):
        with self.assertRaisesRegex(ValueError, "independent reviewed labels"):
            validate_case({**case(), "label_status": "draft"})


if __name__ == "__main__":
    unittest.main()
