"""Independent scalar GF(2) semantics for bit-mask matrix certificates.

This module deliberately uses row-major Boolean matrices and scalar dot
products, not the bit-mask operations in rank_factorization. It is an
executable cross-check oracle; it is not a Lean proof of Python refinement.
"""

def columns_to_rows(rows, columns):
    """Decode integer column masks into an ``rows × len(columns)`` GF(2) matrix."""
    if type(rows) is not int or rows < 0 or type(columns) is not list:
        raise ValueError("invalid matrix shape")
    if any(type(c) is not int or c < 0 or c.bit_length() > rows for c in columns):
        raise ValueError("invalid binary column")
    return [[(columns[j] >> i) & 1 for j in range(len(columns))]
            for i in range(rows)]


def multiply(left, right, *, right_columns=None):
    """Multiply rectangular row-major matrices over GF(2).

    ``right_columns`` is required when ``right`` has zero rows, because a
    Python list-of-rows cannot otherwise retain the width of a 0×k matrix.
    """
    if type(left) is not list or type(right) is not list:
        raise ValueError("matrices must be lists")
    inner = len(left[0]) if left else len(right)
    if any(type(row) is not list or len(row) != inner for row in left):
        raise ValueError("ragged left matrix")
    if right:
        width = len(right[0])
    else:
        if type(right_columns) is not int or right_columns < 0:
            raise ValueError("right_columns required for zero-row matrix")
        width = right_columns
    if any(type(row) is not list or len(row) != width for row in right):
        raise ValueError("ragged right matrix")
    if len(right) != inner:
        raise ValueError("matrix dimensions do not compose")
    if any(type(x) is not int or x not in (0, 1) for row in left + right for x in row):
        raise ValueError("entries must be bits")
    return [[sum(left[i][k] * right[k][j] for k in range(inner)) % 2
             for j in range(width)] for i in range(len(left))]


def identity(size):
    """Return the scalar GF(2) identity, including the 0 × 0 identity."""
    if type(size) is not int or size < 0:
        raise ValueError("invalid identity size")
    return [[int(i == j) for j in range(size)] for i in range(size)]


def certificate_equations(rows, columns, packet):
    """Check A=BC, LB=I and CR=I using only scalar GF(2) operations."""
    A = columns_to_rows(rows, columns)
    if type(packet) is not dict or set(packet) != {"rank", "B", "C", "L", "R"}:
        raise ValueError("invalid certificate")
    rank = packet['rank']
    if type(rank) is not int or rank < 0:
        raise ValueError("invalid rank")
    B = columns_to_rows(rows, packet['B'])
    C = columns_to_rows(rank, packet['C'])
    L = columns_to_rows(rank, packet['L'])
    R = columns_to_rows(len(columns), packet['R'])
    return (multiply(B, C, right_columns=len(packet['C'])) == A and
            multiply(L, B, right_columns=len(packet['B'])) == identity(rank) and
            multiply(C, R, right_columns=len(packet['R'])) == identity(rank))
