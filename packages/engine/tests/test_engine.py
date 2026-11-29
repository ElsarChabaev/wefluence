import numpy as np
import pytest

from wefluence_engine import (
    CampaignGoal,
    ChannelStats,
    HashingEmbedder,
    InMemoryVectorIndex,
    MatchingEngine,
    Profile,
    Requirements,
    SignalKind,
    cosine,
    fuse,
    l2_normalize,
    performance_score,
)
from wefluence_engine.domains import recruiting
from wefluence_engine.domains.influencer import CREATOR
from wefluence_engine.samples import demo_campaign_oat_drink, demo_creators


@pytest.fixture()
def engine() -> MatchingEngine:
    e = MatchingEngine(HashingEmbedder(dim=512))
    for p in demo_creators():
        e.upsert(p)
    return e


# --- vector primitives ---------------------------------------------------
def test_l2_normalize_unit_length_and_zero_safe():
    v = l2_normalize(np.array([3.0, 4.0]))
    assert np.isclose(np.linalg.norm(v), 1.0)
    assert not l2_normalize(np.zeros(4)).any()


def test_cosine_bounds():
    a = np.array([1.0, 0.0])
    assert cosine(a, a) == pytest.approx(1.0)
    assert cosine(a, -a) == pytest.approx(-1.0)
    assert cosine(a, np.zeros(2)) == 0.0


def test_fuse_ignores_kpi_and_is_normalised():
    parts = {
        SignalKind.CONTENT: np.array([1.0, 0.0, 0.0]),
        SignalKind.VALUES: np.array([0.0, 1.0, 0.0]),
        SignalKind.KPI: np.array([0.0, 0.0, 100.0]),
    }
    v = fuse(parts)
    assert np.isclose(np.linalg.norm(v), 1.0)
    assert v[2] == 0.0  # performative signals never shape identity


def test_fuse_empty_raises():
    with pytest.raises(ValueError):
        fuse({SignalKind.KPI: np.ones(3)})


# --- embedder ------------------------------------------------------------
def test_hashing_embedder_deterministic_and_topical():
    emb = HashingEmbedder(dim=256)
    a = emb.embed_one("vegane Rezepte und Nachhaltigkeit")
    b = emb.embed_one("vegane Rezepte und Nachhaltigkeit")
    c = emb.embed_one("Supercar Unboxing und Krypto")
    assert np.allclose(a, b)
    assert cosine(a, emb.embed_one("vegan Rezept nachhaltig")) > cosine(a, c)


# --- index ---------------------------------------------------------------
def test_index_upsert_search_remove():
    idx = InMemoryVectorIndex(3)
    idx.upsert("x", np.array([1.0, 0, 0]))
    idx.upsert("y", np.array([0, 1.0, 0]))
    idx.upsert("x", np.array([0.9, 0.1, 0]))  # update in place
    assert len(idx) == 2
    assert idx.search(np.array([1.0, 0, 0]), 1)[0][0] == "x"
    assert [k for k, _ in idx.search(np.array([1.0, 0, 0]), 5, allowed={"y"})] == ["y"]
    idx.remove("x")
    assert len(idx) == 1 and "x" not in idx


def test_index_dim_mismatch():
    with pytest.raises(ValueError):
        InMemoryVectorIndex(3).upsert("a", np.ones(4))


# --- performance / popularity bias --------------------------------------
def test_performance_score_saturates_reach():
    small = Profile("a", "creator", channels=[ChannelStats("ig", 20_000, 0.07)])
    huge = Profile("b", "creator", channels=[ChannelStats("ig", 5_000_000, 0.01)])
    assert 0 <= performance_score(huge) <= 1
    # Strong engagement beats raw reach.
    assert performance_score(small) > performance_score(huge)


# --- end-to-end matching -------------------------------------------------
def test_value_aligned_micro_creator_beats_off_topic_mega_creator(engine):
    matches = engine.match(demo_campaign_oat_drink(), CREATOR, k=5)
    ids = [m.id for m in matches]
    assert ids[0] == "cr_lena"
    assert ids.index("cr_lena") < ids.index("cr_max")
    top = matches[0]
    assert 0 <= top.fit_score <= 100
    assert "vegan" in top.shared_topics
    assert "fit" in top.explain()


def test_hard_requirements_filter(engine):
    req = Requirements(platforms={"youtube"}, min_followers=30_000)
    ids = {m.id for m in engine.match(demo_campaign_oat_drink(), CREATOR, requirements=req)}
    assert ids == {"cr_aylin", "cr_jonas"}


def test_requirements_explain_reasons(engine):
    max_profile = engine.get(CREATOR, "cr_max").profile
    reasons = engine.explain_rejection(max_profile, Requirements(max_followers=100_000, topics={"vegan"}))
    assert any("followers" in r for r in reasons)
    assert any("topic" in r for r in reasons)


def test_min_fit_threshold_and_goal_presets(engine):
    goal = CampaignGoal.BRAND_VALUES
    all_m = engine.match(demo_campaign_oat_drink(), CREATOR, goal=goal)
    assert len(all_m) == 5
    threshold = all_m[1].score.total
    strict = engine.match(demo_campaign_oat_drink(), CREATOR, goal=goal, min_fit=threshold)
    assert [m.id for m in strict] == [m.id for m in all_m[:2]]
    # Different goals produce different (valid) weightings.
    aw = engine.match(demo_campaign_oat_drink(), CREATOR, goal=CampaignGoal.AWARENESS)
    assert {m.id: m.score.total for m in aw} != {m.id: m.score.total for m in all_m}


def test_symmetric_creator_view(engine):
    engine.upsert(demo_campaign_oat_drink())
    lena = engine.get(CREATOR, "cr_lena")
    offers = engine.match(lena, "campaign", k=3)
    assert offers and offers[0].id == "cp_oat"


def test_remove_profile(engine):
    engine.remove(CREATOR, "cr_lena")
    assert engine.size(CREATOR) == 4
    assert "cr_lena" not in {m.id for m in engine.match(demo_campaign_oat_drink(), CREATOR)}


def test_profile_without_evidence_rejected():
    with pytest.raises(ValueError):
        MatchingEngine().upsert(Profile("empty", "creator"))


# --- domain-agnostic claim ----------------------------------------------
def test_recruiting_domain_without_core_changes():
    e = MatchingEngine(HashingEmbedder(dim=512))
    e.upsert(
        recruiting.candidate_profile(
            "c1",
            "Kandidatin A",
            experience=["Backend Entwicklung Python Datenbanken Vektorsuche"],
            motivation=["Open Source", "Wissen teilen", "Verantwortung"],
            working_style=["ruhig", "gründlich", "dokumentiert"],
            skills=["python", "sql"],
        )
    )
    e.upsert(
        recruiting.candidate_profile(
            "c2",
            "Kandidat B",
            experience=["Vertrieb Kaltakquise Abschlussquote"],
            motivation=["Provision", "Status", "Wettbewerb"],
            working_style=["laut", "schnell"],
            skills=["sales"],
        )
    )
    role = recruiting.role_profile(
        "r1",
        "Backend Engineer Matching",
        responsibilities=["Python Services und Vektorsuche entwickeln"],
        culture=["Open Source", "Wissen teilen"],
        team_style=["ruhig", "dokumentiert"],
        skills=["python"],
    )
    res = e.match(role, recruiting.CANDIDATE, weights=recruiting.RECRUITING_WEIGHTS)
    assert res[0].id == "c1"
