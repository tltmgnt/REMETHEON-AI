import itertools
import unittest

from remetheon.memory import gf2_bitmask_reference as ref
from remetheon.memory import rank_factorization as packed


class GF2BitmaskReferenceTests(unittest.TestCase):
    def test_all_small_rectangular_matrix_products(self):
        # Exhaust all A (m×n) and B (n×k) for small shapes, including
        # zero-dimensional boundaries. The oracle uses scalar dot products.
        for m, n, k in ((0, 0, 0), (0, 2, 3), (2, 0, 3),
                        (1, 2, 1), (2, 2, 2), (2, 3, 2)):
            left_count = 1 << (m * n)
            right_count = 1 << (n * k)
            for left_bits in range(left_count):
                left_rows = [[(left_bits >> (i*n+j)) & 1 for j in range(n)]
                             for i in range(m)]
                left_columns = [sum(left_rows[i][j] << i for i in range(m))
                                for j in range(n)]
                for right_bits in range(right_count):
                    right_rows = [[(right_bits >> (i*k+j)) & 1 for j in range(k)]
                                  for i in range(n)]
                    right_columns = [sum(right_rows[i][j] << i for i in range(n))
                                     for j in range(k)]
                    expected = ref.multiply(left_rows, right_rows, right_columns=k)
                    actual_columns = packed._multiply(left_columns, right_columns)
                    self.assertEqual(ref.columns_to_rows(m, actual_columns), expected)

    def test_factorizer_certificates_against_scalar_semantics(self):
        for rows, n in ((0, 0), (0, 3), (3, 0), (2, 3), (3, 2)):
            for columns in itertools.product(range(1 << rows), repeat=n):
                packet = packed.factorize(rows, list(columns))
                self.assertTrue(ref.certificate_equations(rows, list(columns), packet))
                self.assertEqual(packed.verify(rows, list(columns), packet), packet['rank'])

    def test_oracle_rejects_malformed_inputs(self):
        with self.assertRaises(ValueError):
            ref.columns_to_rows(1, [2])
        with self.assertRaises(ValueError):
            ref.multiply([[1, 0]], [[1, 0]])
        with self.assertRaises(ValueError):
            ref.multiply([[2]], [[1]])


if __name__ == "__main__":
    unittest.main()
