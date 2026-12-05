import Mathlib

/-!
A first formal refinement step for the split rank certificate.

The image equivalence and coordinate uniqueness results hold for arbitrary
finite dimensions, including zero dimensions. This file does not yet claim
the finrank equality or the Python bit-mask refinement; those remain separate
obligations in FV-01 and FV-02.
-/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance

theorem rank_image_equivalence {m n r k : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (C : Matrix (Fin r) (Fin n) (ZMod 2))
    (R : Matrix (Fin n) (Fin r) (ZMod 2))
    (ha : A = B * C) (hr : C * R = 1)
    (y : Matrix (Fin m) (Fin k) (ZMod 2)) :
    (∃ x : Matrix (Fin n) (Fin k) (ZMod 2), A * x = y) ↔
    (∃ z : Matrix (Fin r) (Fin k) (ZMod 2), B * z = y) := by
  constructor
  · rintro ⟨x, hx⟩
    refine ⟨C * x, ?_⟩
    rw [← Matrix.mul_assoc, ← ha, hx]
  · rintro ⟨z, hz⟩
    refine ⟨R * z, ?_⟩
    rw [ha, Matrix.mul_assoc B C (R * z), ← Matrix.mul_assoc C R z, hr,
      Matrix.one_mul, hz]

theorem rank_coordinate_unique {m r k : Nat}
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (L : Matrix (Fin r) (Fin m) (ZMod 2))
    (hl : L * B = 1)
    (x y : Matrix (Fin r) (Fin k) (ZMod 2))
    (h : B * x = B * y) : x = y := by
  have h' := congrArg (fun z => L * z) h
  simpa only [← Matrix.mul_assoc, hl, Matrix.one_mul] using h'

end MathOS.Assurance

#print axioms MathOS.Assurance.rank_image_equivalence
#print axioms MathOS.Assurance.rank_coordinate_unique
