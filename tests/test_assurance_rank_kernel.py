"""Candidate independent rank proposition and axiom controls.

Requires the exact trusted Mathlib checkout. Run with MATHOS_MATHLIB_ROOT set;
a skipped test is not formal evidence. No replay is claimed until executed.
"""
import os
from pathlib import Path
import tempfile
import unittest

from remetheon.memory import mathlib_adapter as ml
from mathos.research.lean_first import _parse_axioms

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = """
set_option autoImplicit false
theorem assurance_rank_reference {m n r : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (C : Matrix (Fin r) (Fin n) (ZMod 2))
    (L : Matrix (Fin r) (Fin m) (ZMod 2))
    (R : Matrix (Fin n) (Fin r) (ZMod 2))
    (h : MathOS.RankCertificate.check A B C L R = true) :
    L * A = C ∧ A * R = B :=
  MathOS.RankCertificate.recover A B C L R h
#print axioms assurance_rank_reference
#print axioms MathOS.RankCertificate.sound
#print axioms MathOS.RankCertificate.recover
"""

@unittest.skipUnless(os.environ.get("MATHOS_MATHLIB_ROOT"), "pinned Mathlib unavailable")
class RankKernelAssurance(unittest.TestCase):
    def run_source(self, source):
        root, before = ml._environment(os.environ["MATHOS_MATHLIB_ROOT"], 180)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Check.lean"
            path.write_text(source, encoding="utf-8")
            process = ml._run(["lake", "env", "lean", str(path)], root, 180)
            self.assertEqual(path.read_text(encoding="utf-8"), source)
        _, after = ml._environment(root, 180)
        self.assertEqual(before, after)
        return process

    def test_exact_named_reference_and_transitive_axioms(self):
        source = (ROOT / "formal/RankFactorization.lean").read_text(encoding="utf-8")
        p = self.run_source(source + "\\n" + REFERENCE)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for name in ("assurance_rank_reference", "MathOS.RankCertificate.sound",
                     "MathOS.RankCertificate.recover"):
            _parse_axioms(p.stdout, name)
        # Same matrix dimensions, different proposition. The proof must not fit.
        wrong = REFERENCE.replace("A * R = B :=", "A * R = 0 :=")
        self.assertNotEqual(self.run_source(source + "\\n" + wrong).returncode, 0)

    def test_custom_axiom_and_sorry_are_not_accepted_as_evidence(self):
        source = """import Mathlib
axiom assurance_forbidden : False
theorem assurance_bad : False := assurance_forbidden
#print axioms assurance_bad
theorem assurance_sorry : False := by sorry
#print axioms assurance_sorry
"""
        p = self.run_source(source)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for name in ("assurance_bad", "assurance_sorry"):
            with self.assertRaises(RuntimeError):
                _parse_axioms(p.stdout, name)

    def test_candidate_refinement(self):
        source = (ROOT / "formal/assurance/RankRefinement.lean").read_text(encoding="utf-8")
        p = self.run_source(source)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for name in ("MathOS.Assurance.rank_image_equivalence",
                     "MathOS.Assurance.rank_coordinate_unique",
                     "MathOS.Assurance.rank_eq_of_split_factorization"):
            _parse_axioms(p.stdout, name)


if __name__ == "__main__":
    unittest.main()
