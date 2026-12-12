from datetime import date

from talent_scout.analysis.metrics import measure
from talent_scout.jobs.tool import deduplicate
from talent_scout.schemas import Posting


def test_pay_and_skills():
    jobs = [
        Posting(
            id=str(i),
            company="Team",
            location="Austin",
            title="Data Analyst",
            url="",
            posted=date.today(),
            low=pay,
            period=period,
            currency="USD",
            description=str(i),
        )
        for i, (pay, period) in enumerate(
            [(50, "hour"), (100000, "year"), (90000, "year"), (10, "unknown"), (None, "year")]
        )
    ]
    assert len(list(deduplicate(jobs + [jobs[0]]))) == 5
    metrics, insights = measure(jobs, {"1": ["Postgres", "PostgreSQL"]}, 1, "USD")
    assert metrics["median"] == 100000
    assert metrics["middle_50"] == [95000, 102000]
    assert metrics["disclosure_pct"] == 80
    assert metrics["skills"] == {"PostgreSQL": 1}
    assert insights[1].count == 3


def test_empty_sample():
    metrics, _ = measure([], {}, None, "GBP")
    assert metrics["median"] is None
    assert metrics["disclosure_pct"] is None
