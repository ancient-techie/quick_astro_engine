"""Natural, temporary and compound relationships (BPHS 3.55-58)."""

from __future__ import annotations

import pytest

from quick_astro_engine.chart.relations import (
    NATURAL_RELATIONS,
    CompoundRelation,
    NaturalRelation,
    TemporaryRelation,
    compound_relation,
    natural_relation,
    natural_relation_by_rule,
    relationship,
    relationship_matrix,
    temporary_relation,
)
from quick_astro_engine.chart.signs import SEVEN_PLANETS
from quick_astro_engine.constants import Body

Su, Mo, Ma, Me, Ju, Ve, Sa = SEVEN_PLANETS
F, N, E = NaturalRelation.FRIEND, NaturalRelation.NEUTRAL, NaturalRelation.ENEMY

# Standard published natural-friendship table: BPHS 3.55 as tabulated in
# docs/research/03_vargas_dasha_dignity.md §3.4 (friends / neutral / enemies).
STANDARD_TABLE = {
    Su: ({Mo, Ma, Ju}, {Me}, {Ve, Sa}),
    Mo: ({Su, Me}, {Ma, Ju, Ve, Sa}, set()),
    Ma: ({Su, Mo, Ju}, {Ve, Sa}, {Me}),
    Me: ({Su, Ve}, {Ma, Ju, Sa}, {Mo}),
    Ju: ({Su, Mo, Ma}, {Sa}, {Me, Ve}),
    Ve: ({Me, Sa}, {Ma, Ju}, {Su, Mo}),
    Sa: ({Me, Ve}, {Ju}, {Su, Mo, Ma}),
}


def test_rule_reproduces_standard_table_exactly():
    for p, (friends, neutral, enemies) in STANDARD_TABLE.items():
        assert friends | neutral | enemies == set(SEVEN_PLANETS) - {p}
        for q in friends:
            assert natural_relation_by_rule(p, q) is F, (p, q)
        for q in neutral:
            assert natural_relation_by_rule(p, q) is N, (p, q)
        for q in enemies:
            assert natural_relation_by_rule(p, q) is E, (p, q)


def test_lookup_table_equals_rule():
    for p in SEVEN_PLANETS:
        for q in SEVEN_PLANETS:
            if p is not q:
                assert NATURAL_RELATIONS[p][q] is natural_relation_by_rule(p, q)
                assert natural_relation(p, q) is NATURAL_RELATIONS[p][q]


def test_natural_relation_not_symmetric():
    # Moon is friendly to Mercury, Mercury is hostile to the Moon (BPHS 3.55).
    assert natural_relation(Mo, Me) is F and natural_relation(Me, Mo) is E


def test_nodes_and_self_rejected():
    with pytest.raises(ValueError):
        natural_relation(Body.RAHU, Su)
    with pytest.raises(ValueError):
        natural_relation(Su, Body.KETU)
    with pytest.raises(ValueError):
        natural_relation(Su, Su)


def test_temporary_friend_houses():
    # BPHS 3.56: friends in 2, 3, 4, 10, 11, 12 from each other.
    friends = {h for h in range(1, 13) if temporary_relation(0, h - 1) is TemporaryRelation.FRIEND}
    assert friends == {2, 3, 4, 10, 11, 12}


def test_temporary_relation_symmetric_for_all_sign_pairs():
    for a in range(12):
        for b in range(12):
            assert temporary_relation(a, b) is temporary_relation(b, a)


def test_compound_table():
    T, X = TemporaryRelation.FRIEND, TemporaryRelation.ENEMY
    assert compound_relation(F, T) is CompoundRelation.GREAT_FRIEND
    assert compound_relation(F, X) is CompoundRelation.NEUTRAL
    assert compound_relation(N, T) is CompoundRelation.FRIEND
    assert compound_relation(N, X) is CompoundRelation.ENEMY
    assert compound_relation(E, T) is CompoundRelation.NEUTRAL
    assert compound_relation(E, X) is CompoundRelation.GREAT_ENEMY


def test_relationship_and_matrix():
    # Sun in Aries (0), Moon in Cancer (3): Moon is 4th from Sun -> temporary friend;
    # Sun's natural view of the Moon is friend -> great friend.
    r = relationship(Su, Mo, 0, 3)
    assert r.compound is CompoundRelation.GREAT_FRIEND
    signs = {b: i for i, b in enumerate(SEVEN_PLANETS)}
    m = relationship_matrix(signs)
    assert len(m) == 7 and all(len(v) == 6 for v in m.values())
    # Mars (sign 2) and Saturn (sign 6): 5th apart -> temporary enemy;
    # Mars's natural view of Saturn is neutral -> enemy.
    assert m[Ma][Sa].compound is CompoundRelation.ENEMY
