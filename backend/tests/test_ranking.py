from datetime import datetime, timedelta, timezone

from app.services.ranking_service import env_compatible, score

NOW = datetime.now(timezone.utc)


def test_formula_weights():
    c = score(1.0, "verified", NOW, 10, 0, NOW)
    assert c["final"] == round(0.5 * 1 + 0.3 * 1 + 0.1 * 1 + 0.1 * (11 / 12), 4)
    assert all(0 <= v <= 1 for v in c.values())


def test_verified_beats_unverified_at_equal_relevance():
    assert score(0.6, "verified", NOW, 0, 0, NOW)["final"] > score(0.6, "unverified", NOW, 0, 0, NOW)["final"]


def test_recency_and_reuse_feedback():
    assert score(.5, "verified", NOW, 0, 0, NOW)["recency"] > score(.5, "verified", NOW - timedelta(days=90), 0, 0, NOW)["recency"]
    assert score(.5, "verified", NOW, 5, 0, NOW)["reuse"] > score(.5, "verified", NOW, 0, 5, NOW)["reuse"]


def test_env_filter():
    assert env_compatible({"language": "python"}, {"language": "Python"})
    assert not env_compatible({"language": "python"}, {"language": "go"})
    assert env_compatible({}, {"language": "go"})
