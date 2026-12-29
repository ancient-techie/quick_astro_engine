"""Exhaustive boundary sweeps for every registered varga rule.

For every division edge in every sign we check the value just below the edge
and the value exactly at the edge (half-open parts ``[a, b)``, research note
docs/research/03_vargas_dasha_dignity.md §1.1).  Expected signs come from an
independent re-statement of the BPHS ch.6 start-sign rules written here in
the test (start sign + step per part), not from the engine's tables.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

from quick_astro_engine.vargas import (
    VARGA_REGISTRY,
    VargaConvention,
    get_rule,
    varga_position,
)
from quick_astro_engine.vargas.arith import EDGE_SNAP_DEG, equal_part, unequal_part

BELOW = 1e-7  # well outside the 1e-9 deg snap tolerance

ODD = (0, 2, 4, 6, 8, 10)


def odd(s: int) -> bool:
    return s % 2 == 0


# Independent statement of BPHS ch.6 rules: (start sign of part 0, step per part).
def bphs_start_step(n: int, s: int) -> tuple[int, int]:
    mod3 = s % 3  # 0 movable, 1 fixed, 2 dual
    elem = s % 4  # 0 fire, 1 earth, 2 air, 3 water
    if n == 1:
        return s, 0
    if n == 3:  # 1st, 5th, 9th
        return s, 4
    if n == 4:  # 1st, 4th, 7th, 10th
        return s, 3
    if n == 7:  # odd from sign, even from 7th
        return (s if odd(s) else s + 6), 1
    if n == 9:  # movable: sign; fixed: 9th; dual: 5th
        return s + (0, 8, 4)[mod3], 1
    if n == 10:  # odd from sign, even from 9th
        return (s if odd(s) else s + 8), 1
    if n in (12, 60):  # from the sign
        return s, 1
    if n in (16, 45):  # Aries / Leo / Sagittarius by modality
        return (0, 4, 8)[mod3], 1
    if n == 20:  # Aries / Sagittarius / Leo by modality
        return (0, 8, 4)[mod3], 1
    if n == 24:  # odd Leo, even Cancer
        return (4 if odd(s) else 3), 1
    if n == 27:  # fire Ar, earth Cn, air Li, water Cp
        return (0, 3, 6, 9)[elem], 1
    if n == 40:  # odd Aries, even Libra
        return (0 if odd(s) else 6), 1
    raise AssertionError(n)


def expected_bphs(n: int, s: int, k: int) -> int:
    if n == 2:  # odd: Leo, Cancer; even: Cancer, Leo
        return (4, 3)[k] if odd(s) else (3, 4)[k]
    start, step = bphs_start_step(n, s)
    return (start + step * k) % 12


EQUAL_BPHS = (2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 40, 45, 60)


def edge_longitude(s: int, k: int, n: int) -> float:
    # absolute longitude computed in floating point, as a user would
    return 30.0 * s + 30.0 * k / n


@pytest.mark.parametrize("n", EQUAL_BPHS)
def test_bphs_equal_part_edges_every_sign(n):
    for s in range(12):
        for k in range(n):
            lon = edge_longitude(s, k, n)
            sign, part, deg = varga_position(lon, n)
            assert part == k, (n, s, k)
            assert sign == expected_bphs(n, s, k), (n, s, k)
            assert deg is not None and 0.0 <= deg < 1e-6  # at the edge: 0 deg of varga sign
            below = lon - BELOW
            if k == 0:
                # previous sign, last part
                ps = (s - 1) % 12
                sign_b, part_b, deg_b = varga_position(below % 360.0, n)
                assert part_b == n - 1
                assert sign_b == expected_bphs(n, ps, n - 1)
            else:
                sign_b, part_b, deg_b = varga_position(below, n)
                assert part_b == k - 1, (n, s, k)
                assert sign_b == expected_bphs(n, s, k - 1)
            assert deg_b is not None and 30.0 - 1e-4 < deg_b < 30.0


@pytest.mark.parametrize("n", EQUAL_BPHS)
def test_bphs_monotone_within_each_sign(n):
    # Part index never decreases across the sign, and each step of one part
    # advances the varga sign by the rule's step (D2 toggles Leo/Cancer).
    for s in range(12):
        prev_part = -1
        prev_sign = None
        for i in range(30 * 64):
            d = i / 64.0
            sign, part, _ = get_rule(n).place(s, d)
            assert part >= prev_part
            if part != prev_part and prev_sign is not None and n != 2:
                _, step = bphs_start_step(n, s)
                assert sign == (prev_sign + step * (part - prev_part)) % 12
            prev_part, prev_sign = part, sign
        assert prev_part == n - 1


D30_ODD = ((0, 0), (5, 10), (10, 8), (18, 2), (25, 6))  # (edge, sign): Ar Aq Sg Ge Li
D30_EVEN = ((0, 1), (5, 5), (12, 11), (20, 9), (25, 7))  # Ta Vi Pi Cp Sc


def test_d30_bphs_edges_every_sign():
    # BPHS 6.27-28: odd 5/5/8/7/5 Ma Sa Ju Me Ve; even reversed.
    for s in range(12):
        table = D30_ODD if odd(s) else D30_EVEN
        for i, (edge, sign) in enumerate(table):
            got = varga_position(30.0 * s + edge, 30)
            assert got == (sign, i, None), (s, edge)
            if i:
                below = varga_position(30.0 * s + edge - BELOW, 30)
                assert below == (table[i - 1][1], i - 1, None)
        # last value in the sign
        assert varga_position(30.0 * s + 30 - BELOW, 30)[:2] == (table[-1][1], 4)


def test_d1_identity_at_every_sign_edge():
    for s in range(12):
        assert varga_position(30.0 * s, 1) == (s, 0, 0.0)
        sign, part, deg = varga_position(30.0 * s - BELOW + (360.0 if s == 0 else 0.0), 1)
        assert sign == (s - 1) % 12 and part == 0 and deg == pytest.approx(30.0 - BELOW)


# --- generic families, independently restated --------------------------------


def generic_expected(conv: VargaConvention, n: int, s: int, k: int) -> int | None:
    C = VargaConvention
    if conv is C.PARIVRITTI:
        return (n * s + k) % 12
    if conv is C.PARIVRITTI_EVEN_REVERSE:
        return (n * s + (k if odd(s) else n - 1 - k)) % 12
    if conv is C.SOMANATHA:
        j = n * (s // 2) + k
        return j % 12 if odd(s) else (11 - j) % 12
    if conv is C.EVEN_BACKWARD:
        return expected_bphs(n, s, k) if odd(s) else (expected_bphs(n, s, 0) - k) % 12
    if conv is C.EVEN_ENDS_IN_SEVENTH:
        return (s + k) % 12 if odd(s) else (s - k) % 12
    if conv is C.EVEN_BACKWARD_FROM_REVERSE_NINTH:
        return (s + k) % 12 if odd(s) else (s - 8 - k) % 12
    if conv is C.DOUBLE_REVERSE:
        return (4 + k) % 12
    if conv is C.JAGANNATHA:
        return ((0, 9, 6, 3)[s % 4] + 4 * k) % 12
    if conv is C.CYCLIC_FROM_SIGN:
        return (s + k) % 12
    return None


NON_BPHS = sorted(
    (key for key in VARGA_REGISTRY if key[1] is not VargaConvention.BPHS),
    key=lambda t: (t[0], t[1].value),
)


@pytest.mark.parametrize("key", NON_BPHS, ids=lambda t: f"D{t[0]}-{t[1].value}")
def test_variant_edges_every_sign(key):
    n, conv = key
    rule = get_rule(n, conv)
    for s in range(12):
        for k in range(n):
            exp = generic_expected(conv, n, s, k)
            assert exp is not None, key
            sign, part, _ = rule.place(s, 30.0 * k / n)
            assert (sign, part) == (exp, k), (key, s, k)
            if k:
                sign, part, _ = rule.place(s, 30.0 * k / n - BELOW)
                assert (sign, part) == (generic_expected(conv, n, s, k - 1), k - 1)


@pytest.mark.parametrize("key", sorted(VARGA_REGISTRY, key=lambda t: (t[0], t[1].value)))
def test_every_rule_returns_valid_signs(key):
    rule = get_rule(*key)
    for s in range(12):
        for i in range(30 * 8):
            sign, part, deg = rule.place(s, i / 8.0)
            assert 0 <= sign <= 11
            assert 0 <= part < max(key[0], 5)
            assert deg is None or 0.0 <= deg < 30.0


# --- arithmetic helpers ---------------------------------------------------------


@pytest.mark.parametrize("n", (7, 9, 27, 45))
def test_inexact_edges_snap_both_sides(n):
    # 30/7, 30/9 ... are not floats; values within 1e-9 deg of the exact edge
    # count as on it, values beyond count normally.
    for k in range(1, n):
        exact = Fraction(30 * k, n)
        f = float(exact)
        assert equal_part(f, n) == (k, 0)
        assert equal_part(float(exact - Fraction(EDGE_SNAP_DEG) / 2), n)[0] == k
        assert equal_part(float(exact - Fraction(EDGE_SNAP_DEG) * 3), n)[0] == k - 1


def test_equal_part_last_part_never_overflows():
    for n in (2, 7, 9, 60):
        assert equal_part(30.0 - 1e-13, n)[0] == n - 1
        assert equal_part(29.999999999999996, n)[0] == n - 1


def test_equal_part_rejects_out_of_range():
    with pytest.raises(ValueError):
        equal_part(30.0, 9)
    with pytest.raises(ValueError):
        equal_part(-0.1, 9)


def test_unequal_part():
    edges = (0, 5, 10, 18, 25, 30)
    assert [unequal_part(d, edges) for d in (0, 4.999, 5, 9.99, 10, 17.9, 18, 24.9, 25, 29.9)] == [
        0, 0, 1, 1, 2, 2, 3, 3, 4, 4,
    ]  # fmt: skip
