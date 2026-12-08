import copy
import unittest

from mathos.research.topos_adapter import create_packet, validate_packet, submit_verification
from mathos.research.unified_research import UnifiedResearch
from mathos.research import domain_router


class ToposAdapterTests(unittest.TestCase):
    def packet(self):
        return create_packet(
            claim="The tested finite instance has four primes below ten.",
            domain="number_theory",
            assumptions=["The input bound is ten."],
            hypotheses=["The count is four."],
            evidence=[{"locator": "fixture://prime-count/10",
                       "description": "Locally generated finite check.",
                       "provenance": "unverified", "sha256": None}],
            counterexamples=[],
            proof_obligations=["Replay the exact native domain certificate."],
        )

    def test_packet_round_trip_and_tamper_detection(self):
        packet = self.packet()
        self.assertEqual(validate_packet(packet), packet)
        altered = copy.deepcopy(packet)
        altered["claim"] = "A stronger unsupported universal claim."
        with self.assertRaises(ValueError):
            validate_packet(altered)

    def test_strict_evidence_contract(self):
        with self.assertRaises(ValueError):
            create_packet(claim="Claim", domain="math",
                          evidence=[{"locator": "x", "description": "",
                                     "provenance": "verified", "sha256": None}])
        with self.assertRaises(ValueError):
            create_packet(claim="Claim", domain="math", disposition="proved")

    def test_submits_only_explicit_native_target(self):
        queue = UnifiedResearch(":memory:")
        try:
            packet = self.packet()
            result = submit_verification(
                queue, packet, domain_router.request("prime.count", {"n": 10}))
            self.assertEqual(result["packet_id"], packet["packet_id"])
            self.assertEqual(result["assurance"], "pending_native_replay")
            self.assertEqual(queue.domain_status(result["verification_job"]["id"])["status"],
                             "queued")
        finally:
            queue.close()

    def test_rejects_prose_as_verification_target(self):
        queue = UnifiedResearch(":memory:")
        try:
            with self.assertRaises(ValueError):
                submit_verification(queue, self.packet(), {"claim": "therefore proven"})
        finally:
            queue.close()


if __name__ == "__main__":
    unittest.main()
