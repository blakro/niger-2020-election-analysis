"""Do the published tables, map and dashboard agree with the raw CENI export?

Totals are recounted here straight from data/raw, without importing the pipeline.
"""
import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"


@pytest.fixture(scope="module")
def raw():
    df = pd.read_csv(ROOT / "data" / "raw" / "niger_2020_results.csv")
    df.columns = df.columns.str.strip()
    return df


@pytest.fixture(scope="module")
def commune():
    return pd.read_csv(PROC / "commune_summary.csv").set_index("commune_id")


@pytest.fixture(scope="module")
def payload():
    return json.loads((PROC / "dashboard_data.json").read_text(encoding="utf-8"))


def number(series):
    return pd.to_numeric(series.astype(str).str.replace(r"\s", "", regex=True))


def test_every_vote_is_counted_once(raw, commune):
    assert len(commune) == raw["commune_id"].nunique() == 266
    votes = raw.groupby("commune_id")["value"].sum()
    assert (votes == commune["valid_votes"]).all()
    assert (commune["voters"] == commune["valid_votes"] + commune["null_ballots"]).all()
    assert (commune["voters"] <= commune["registered"]).all()


def test_national_ranking(raw):
    national = pd.read_csv(PROC / "national_results.csv").set_index("candidate")
    expected = raw.groupby(raw["candidat"].str.strip())["value"].sum()
    assert len(national) == 30
    assert (national["votes"] == expected.reindex(national.index)).all()
    assert national["pct"].sum() == pytest.approx(100, abs=0.05)
    assert national.index[0] == "Mohamed Bazoum"
    assert national["pct"].iloc[0] == pytest.approx(39.33, abs=0.01)


def test_leader_and_margin(raw, commune):
    ranked = raw.sort_values("value", ascending=False).groupby("commune_id")["value"]
    first, second = ranked.nth(0), ranked.nth(1)
    first.index = raw.loc[first.index, "commune_id"]
    second.index = raw.loc[second.index, "commune_id"]
    margin = (first - second) / commune["valid_votes"] * 100
    assert (margin.sort_index() - commune["margin"].sort_index()).abs().max() < 0.006


def test_missing_polling_stations(raw, commune):
    one = raw.drop_duplicates("commune_id").set_index("commune_id")
    reported = number(one["Nombre de bureaux de vote parvenus"])
    assert (commune["stations_reported"] == reported.reindex(commune.index)).all()
    assert (commune["polling_stations"] - commune["stations_reported"]).sum() == 184


def test_names_are_clean(commune):
    for column in ("region", "department", "commune"):
        assert not commune[column].str.contains(r"^\s|\s$|;").any(), column


def test_all_communes_are_on_the_map(commune, payload):
    on_map = [f["properties"]["commune_id"] for f in payload["geojson"]["features"]]
    assert sorted(on_map) == sorted(commune.index)


def test_regions_show_their_own_leading_candidates(raw, payload):
    votes = raw.assign(c=raw["candidat"].str.strip()).groupby(["Name", "c"])["value"].sum()
    for region, rows in payload["region_candidate"].items():
        expected = votes[region].nlargest(6).index.tolist()
        assert [r["candidate"] for r in rows] == expected + ["Autres"], region
        assert sum(r["share"] for r in rows) == pytest.approx(100, abs=0.05)


def test_dashboard_embeds_the_latest_data_and_nothing_external(payload):
    page = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
    embedded = re.search(r'<script id="election-data" type="application/json">(.*?)</script>', page, re.S).group(1)
    assert json.loads(embedded) == payload
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', page)
