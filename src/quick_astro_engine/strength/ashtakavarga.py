"""Ashtakavarga (T/M): BAV, SAV, Trikona and Ekadhipatya Shodhana, Shodhya Pinda.

Research note docs/research/04_strength_ashtakavarga_yogas.md §3 (R4).
Sources of the benefic-place tables: BPHS-S 66.43-60, Phaladeepika XXII,
Raman's tables (via astrobix), cross-checked in R4 §3.1.  Only the Moon's
and Venus's tables have variant cells (:class:`~.settings.AshtakavargaTable`).

Invariants (M): BAV totals Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56,
Venus 52, Saturn 39; SAV total 337 for every chart and either table.

Contributors are the seven grahas and the lagna; Rahu and Ketu contribute
nothing.  "Houses" are counted inclusively from the contributor's sign
(1 = the contributor's own sign).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ..chart.rasi import RasiChart
from ..constants import Body
from .settings import (
    AshtakavargaTable,
    EkadhipatyaOccupants,
    EkadhipatyaRule,
    StrengthSettings,
    VirgoGunakara,
)
from .tables import SHADBALA_PLANETS

#: Key of the lagna among the contributors.
LAGNA = "Lagna"

_SU, _MO, _MA, _ME, _JU, _VE, _SA = SHADBALA_PLANETS
#: Contributor order used in the prastara: Sun..Saturn, then Lagna.
CONTRIBUTORS: tuple[str, ...] = tuple(b.value for b in SHADBALA_PLANETS) + (LAGNA,)


def _row(*houses: int) -> frozenset[int]:
    return frozenset(houses)


#: (T) Benefic places common to both tables, R4 §3.1:
#: ``BAV_COMMON[planet][contributor] = houses from the contributor``.
BAV_COMMON: dict[Body, dict[str, frozenset[int]]] = {
    _SU: {  # BPHS-S 66.43-45; PD XXII.3 - total 48
        "Sun": _row(1, 2, 4, 7, 8, 9, 10, 11),
        "Moon": _row(3, 6, 10, 11),
        "Mars": _row(1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": _row(3, 5, 6, 9, 10, 11, 12),
        "Jupiter": _row(5, 6, 9, 11),
        "Venus": _row(6, 7, 12),
        "Saturn": _row(1, 2, 4, 7, 8, 9, 10, 11),
        LAGNA: _row(3, 4, 6, 10, 11, 12),
    },
    _MO: {  # BPHS-S 66.46-48; PD XXII.4 - total 49 (variant rows below)
        "Sun": _row(3, 6, 7, 8, 10, 11),
        "Mercury": _row(1, 3, 4, 5, 7, 8, 10, 11),
        "Venus": _row(3, 4, 5, 7, 9, 10, 11),
        "Saturn": _row(3, 5, 6, 11),
        LAGNA: _row(3, 6, 10, 11),
    },
    _MA: {  # BPHS-S 66.49-50 - total 39
        "Sun": _row(3, 5, 6, 10, 11),
        "Moon": _row(3, 6, 11),
        "Mars": _row(1, 2, 4, 7, 8, 10, 11),
        "Mercury": _row(3, 5, 6, 11),
        "Jupiter": _row(6, 10, 11, 12),
        "Venus": _row(6, 8, 11, 12),
        "Saturn": _row(1, 4, 7, 8, 9, 10, 11),
        LAGNA: _row(1, 3, 6, 10, 11),
    },
    _ME: {  # BPHS-S 66.51-52 - total 54
        "Sun": _row(5, 6, 9, 11, 12),
        "Moon": _row(2, 4, 6, 8, 10, 11),
        "Mars": _row(1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": _row(1, 3, 5, 6, 9, 10, 11, 12),
        "Jupiter": _row(6, 8, 11, 12),
        "Venus": _row(1, 2, 3, 4, 5, 8, 9, 11),
        "Saturn": _row(1, 2, 4, 7, 8, 9, 10, 11),
        LAGNA: _row(1, 2, 4, 6, 8, 10, 11),
    },
    _JU: {  # BPHS-S 66.53-55 - total 56
        "Sun": _row(1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Moon": _row(2, 5, 7, 9, 11),
        "Mars": _row(1, 2, 4, 7, 8, 10, 11),
        "Mercury": _row(1, 2, 4, 5, 6, 9, 10, 11),
        "Jupiter": _row(1, 2, 3, 4, 7, 8, 10, 11),
        "Venus": _row(2, 5, 6, 9, 10, 11),
        "Saturn": _row(3, 5, 6, 12),
        LAGNA: _row(1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    _VE: {  # BPHS-S 66.56-58 - total 52 (variant row: Mars)
        "Sun": _row(8, 11, 12),
        "Moon": _row(1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Mercury": _row(3, 5, 6, 9, 11),
        "Jupiter": _row(5, 8, 9, 10, 11),
        "Venus": _row(1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Saturn": _row(3, 4, 5, 8, 9, 10, 11),
        LAGNA: _row(1, 2, 3, 4, 5, 8, 9, 11),
    },
    _SA: {  # BPHS-S 66.59-60 - total 39
        "Sun": _row(1, 2, 4, 7, 8, 10, 11),
        "Moon": _row(3, 6, 11),
        "Mars": _row(3, 5, 6, 10, 11, 12),
        "Mercury": _row(6, 8, 9, 10, 11, 12),
        "Jupiter": _row(5, 6, 11, 12),
        "Venus": _row(6, 11, 12),
        "Saturn": _row(3, 5, 6, 11),
        LAGNA: _row(1, 3, 4, 6, 10, 11),
    },
}

#: (T) Variant cells, R4 §3.1-3.2.  Table A: Phaladeepika XXII.4 text (Jupiter
#: row from its footnote, Varahamihira's reading) and Raman/astrobix (Venus from
#: Mars per Raman and tempora.ltd).  Table B: BPHS-S 66.46-48 / 66.56-58 OCR
#: reading and PD main text.  Table B verified against the Santhanam
#: translation (ch. 66 vv. 20-22, 35-38) via the complement of the karana
#: lists, whose totals check (47 = 96 - 49, 44 = 96 - 52).  Table B is the default.
BAV_VARIANTS: dict[AshtakavargaTable, dict[Body, dict[str, frozenset[int]]]] = {
    AshtakavargaTable.A_RAMAN: {
        _MO: {
            "Moon": _row(1, 3, 6, 7, 10, 11),
            "Mars": _row(2, 3, 5, 6, 9, 10, 11),
            "Jupiter": _row(1, 4, 7, 8, 10, 11, 12),
        },
        _VE: {"Mars": _row(3, 5, 6, 9, 11, 12)},
    },
    AshtakavargaTable.B_BPHS: {
        _MO: {
            "Moon": _row(1, 3, 6, 7, 9, 10, 11),
            "Mars": _row(2, 3, 5, 6, 10, 11),
            "Jupiter": _row(1, 2, 4, 7, 8, 10, 11),
        },
        _VE: {"Mars": _row(3, 4, 6, 9, 11, 12)},
    },
}

#: (M) Expected BAV totals (R4 §3.1) - used as an import-time self-check.
BAV_TOTALS: dict[Body, int] = {_SU: 48, _MO: 49, _MA: 39, _ME: 54, _JU: 56, _VE: 52, _SA: 39}
SAV_TOTAL = 337

#: (T) Rasi gunakara (multipliers) for Shodhya Pinda, Aries..Pisces, R4 §3.6
#: (Raman; Horosoft; PyJHora default).  Virgo is 5, or 6 per PVR's book.
RASI_GUNAKARA: tuple[int, ...] = (7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12)
#: (T) Graha gunakara, BPHS-S 69 table / Raman (R4 §3.6).
GRAHA_GUNAKARA: dict[Body, int] = {_SU: 5, _MO: 5, _MA: 8, _ME: 5, _JU: 10, _VE: 7, _SA: 5}

#: (T) Signs grouped in trikonas (fire, earth, air, water), R4 §3.4.
TRIKONAS: tuple[tuple[int, int, int], ...] = ((0, 4, 8), (1, 5, 9), (2, 6, 10), (3, 7, 11))
#: (T) Sign pairs with one lord, Ekadhipatya (Cancer and Leo exempt), R4 §3.5.
EKADHIPATYA_PAIRS: tuple[tuple[int, int], ...] = ((0, 7), (2, 5), (8, 11), (1, 6), (9, 10))


def bav_table(
    table: AshtakavargaTable = AshtakavargaTable.B_BPHS,
) -> dict[Body, dict[str, frozenset[int]]]:
    """(T) Full benefic-place table: ``[planet][contributor] -> houses``."""
    out = {p: dict(rows) for p, rows in BAV_COMMON.items()}
    for p, rows in BAV_VARIANTS[table].items():
        out[p].update(rows)
    return out


def _self_check() -> None:
    for t in AshtakavargaTable:
        tab = bav_table(t)
        for p, rows in tab.items():
            assert set(rows) == set(CONTRIBUTORS), (t, p)
            assert sum(len(h) for h in rows.values()) == BAV_TOTALS[p], (t, p)


_self_check()


def trikona_shodhana(bindus: tuple[int, ...]) -> tuple[int, ...]:
    """(T) Trikona reduction (BPHS-S 67; PVR), R4 §3.4.

    In each triplicity: a 0 anywhere -> no change; all equal -> all 0;
    otherwise subtract the minimum from each.
    """
    out = list(bindus)
    for group in TRIKONAS:
        vals = [out[s] for s in group]
        if min(vals) == 0:
            continue
        if len(set(vals)) == 1:
            for s in group:
                out[s] = 0
        else:
            m = min(vals)
            for s in group:
                out[s] -= m
    return tuple(out)


def ekadhipatya_shodhana(
    bindus: tuple[int, ...],
    occupied: frozenset[int],
    rule: EkadhipatyaRule = EkadhipatyaRule.SET_EQUAL,
) -> tuple[int, ...]:
    """(T) Ekadhipatya reduction (BPHS-S 68), applied after Trikona, R4 §3.5.

    For each pair of signs with one lord (Cancer/Leo exempt): either 0 or both
    occupied -> no change; neither occupied -> equal: both 0, unequal: both
    the smaller; one occupied -> the occupied sign is unchanged and the empty
    one becomes 0 if it is <= the occupied one, else it is set equal to it
    (``SET_EQUAL``) or reduced by it (``SUBTRACT``).
    """
    out = list(bindus)
    for a, b in EKADHIPATYA_PAIRS:
        va, vb = out[a], out[b]
        if va == 0 or vb == 0:
            continue
        oa, ob = a in occupied, b in occupied
        if oa and ob:
            continue
        if not oa and not ob:
            if va == vb:
                out[a] = out[b] = 0
            else:
                out[a] = out[b] = min(va, vb)
            continue
        occ, emp = (a, b) if oa else (b, a)
        if out[emp] <= out[occ]:
            out[emp] = 0
        elif rule is EkadhipatyaRule.SET_EQUAL:
            out[emp] = out[occ]
        else:
            out[emp] = out[emp] - out[occ]
    return tuple(out)


def rasi_gunakara(virgo: VirgoGunakara = VirgoGunakara.COMMON_5) -> tuple[int, ...]:
    """(T) Rasi multipliers with the chosen Virgo value."""
    g = list(RASI_GUNAKARA)
    g[5] = 6 if virgo is VirgoGunakara.PVR_6 else 5
    return tuple(g)


@dataclass(frozen=True, slots=True)
class BhinnaAshtakavarga:
    """One planet's BAV and its reductions.  Tuples are indexed by sign (0 = Aries)."""

    planet: Body
    #: Prastara: contributor name -> 12 cells of 0/1 (Sun..Saturn, Lagna).
    prastara: dict[str, tuple[int, ...]]
    bindus: tuple[int, ...]
    total: int
    trikona_reduced: tuple[int, ...]
    ekadhipatya_reduced: tuple[int, ...]
    rasi_pinda: int
    graha_pinda: int
    shodhya_pinda: int


@dataclass(frozen=True, slots=True)
class AshtakavargaResult:
    bav: dict[Body, BhinnaAshtakavarga]
    sav: tuple[int, ...]
    sav_total: int
    #: SAV of the reduced BAVs (after Trikona, after Ekadhipatya).
    sav_trikona_reduced: tuple[int, ...]
    sav_ekadhipatya_reduced: tuple[int, ...]
    #: Positions used: sign index of Sun..Saturn and of the lagna.
    signs: dict[str, int]
    settings: StrengthSettings


def ashtakavarga_from_signs(
    signs: Mapping[Body, int],
    lagna_sign: int,
    strength_settings: StrengthSettings | None = None,
    node_signs: Mapping[Body, int] | None = None,
) -> AshtakavargaResult:
    """(T/M) Ashtakavarga from sign positions of Sun..Saturn and the lagna.

    ``node_signs`` (Rahu/Ketu) matter only for the Ekadhipatya occupant
    variants that count the nodes (:class:`~.settings.EkadhipatyaOccupants`).
    """
    ss = strength_settings or StrengthSettings()
    assert ss.ashtakavarga_table is not None
    for b in SHADBALA_PLANETS:
        if not 0 <= signs[b] <= 11:
            raise ValueError(f"sign index of {b.value} must be 0..11")
    if not 0 <= lagna_sign <= 11:
        raise ValueError("lagna sign must be 0..11")
    pos = {b.value: signs[b] for b in SHADBALA_PLANETS}
    pos[LAGNA] = lagna_sign
    occupied = {signs[b] for b in SHADBALA_PLANETS}
    if ss.ekadhipatya_occupants is not EkadhipatyaOccupants.GRAHAS:
        if node_signs is None:
            raise ValueError("node_signs are needed for this Ekadhipatya occupant rule")
        occupied |= set(node_signs.values())
    if ss.ekadhipatya_occupants is EkadhipatyaOccupants.GRAHAS_NODES_LAGNA:
        occupied.add(lagna_sign)
    occ = frozenset(occupied)
    gunakara = rasi_gunakara(ss.virgo_gunakara)

    table = bav_table(ss.ashtakavarga_table)
    bav = {}
    for planet in SHADBALA_PLANETS:
        prastara = {}
        for c in CONTRIBUTORS:
            houses = table[planet][c]
            prastara[c] = tuple(int((s - pos[c]) % 12 + 1 in houses) for s in range(12))
        bindus = tuple(sum(prastara[c][s] for c in CONTRIBUTORS) for s in range(12))
        tri = trikona_shodhana(bindus)
        eka = ekadhipatya_shodhana(tri, occ, ss.ekadhipatya_rule)
        rasi_pinda = sum(v * g for v, g in zip(eka, gunakara, strict=True))
        graha_pinda = sum(eka[signs[b]] * GRAHA_GUNAKARA[b] for b in SHADBALA_PLANETS)
        bav[planet] = BhinnaAshtakavarga(
            planet=planet,
            prastara=prastara,
            bindus=bindus,
            total=sum(bindus),
            trikona_reduced=tri,
            ekadhipatya_reduced=eka,
            rasi_pinda=rasi_pinda,
            graha_pinda=graha_pinda,
            shodhya_pinda=rasi_pinda + graha_pinda,
        )

    def total(attr: str) -> tuple[int, ...]:
        return tuple(sum(getattr(v, attr)[s] for v in bav.values()) for s in range(12))

    sav = total("bindus")
    return AshtakavargaResult(
        bav=bav,
        sav=sav,
        sav_total=sum(sav),
        sav_trikona_reduced=total("trikona_reduced"),
        sav_ekadhipatya_reduced=total("ekadhipatya_reduced"),
        signs=pos,
        settings=ss,
    )


def ashtakavarga(
    chart: RasiChart, strength_settings: StrengthSettings | None = None
) -> AshtakavargaResult:
    """(T/M) Ashtakavarga of a D1 chart (sign positions only)."""
    signs = {b: chart.grahas[b].sidereal.sign_index for b in SHADBALA_PLANETS}
    nodes: dict[Body, int] = {
        b: chart.grahas[b].sidereal.sign_index for b in (Body.RAHU, Body.KETU) if b in chart.grahas
    }
    return ashtakavarga_from_signs(signs, chart.lagna.sign_index, strength_settings, nodes)
