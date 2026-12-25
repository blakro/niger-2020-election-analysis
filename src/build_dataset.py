"""
Build the processed datasets for the 2020 Niger presidential election (1st round).

Pipeline:  data/raw/*  ->  data/processed/*.csv  +  data/processed/dashboard_data.json

The raw export from the CENI (via github.com/grlurton/resultats_election_niger_2020)
is a long table with one row per (commune, candidate) plus commune-level totals
repeated on every row and a couple of leftover index columns. This script:

  1. cleans it into tidy tables,
  2. derives commune / region / national summaries (winner, turnout, margin...),
  3. writes a single JSON payload consumed by the interactive dashboard.

Run from the project root:  python src/build_dataset.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)


def load_results() -> pd.DataFrame:
    """Load the raw commune x candidate table and give it clean column names."""
    df = pd.read_csv(RAW / "niger_2020_results.csv")
    df = df.rename(
        columns={
            "candidat": "candidate",
            "value": "votes",
            "Suffrage exprimés valables": "valid_votes",
            "Nombre total de votants": "voters",
            "Nombre total d'électeurs d'inscrits": "registered",
            "Nombre bulletin nuls": "null_ballots",
            "Nombre de bureaux de vote": "polling_stations",
            "Nombre de bureaux de vote parvenus": "stations_reported",
            "commune_id": "commune_id",
            "Name": "region",
            "dep_name": "department",
            "comm_name": "commune",
        }
    )
    # Trim what survives the CENI export: spaces and one stray semicolon ("TIBIRI (DOUTCHI);").
    for col in ["candidate", "region", "department", "commune"]:
        df[col] = df[col].astype("string").str.strip(" ;")

    keep = [
        "commune_id", "region", "department", "commune",
        "candidate", "votes",
        "registered", "voters", "valid_votes", "null_ballots",
        "polling_stations", "stations_reported",
    ]
    return df[keep].copy()


def build_long(df: pd.DataFrame) -> pd.DataFrame:
    """Tidy long table: one row per commune x candidate with a within-commune share."""
    long = df[["commune_id", "region", "department", "commune", "candidate", "votes"]].copy()
    exprimes = df.groupby("commune_id")["valid_votes"].first()
    long["commune_valid_votes"] = long["commune_id"].map(exprimes)
    long["vote_share"] = (long["votes"] / long["commune_valid_votes"] * 100).round(3)
    return long.sort_values(["commune_id", "votes"], ascending=[True, False])


def build_commune(df: pd.DataFrame) -> pd.DataFrame:
    """One row per commune: totals, turnout, winner, runner-up and margin."""
    totals = (
        df.groupby(["commune_id", "region", "department", "commune"])
        .agg(
            registered=("registered", "first"),
            voters=("voters", "first"),
            valid_votes=("valid_votes", "first"),
            null_ballots=("null_ballots", "first"),
            polling_stations=("polling_stations", "first"),
            stations_reported=("stations_reported", "first"),
        )
        .reset_index()
    )

    # Rank candidates inside each commune to find winner / runner-up.
    ranked = df.sort_values("votes", ascending=False).groupby("commune_id")
    first = ranked.nth(0)[["commune_id", "candidate", "votes"]].rename(
        columns={"candidate": "winner", "votes": "winner_votes"}
    )
    second = ranked.nth(1)[["commune_id", "candidate", "votes"]].rename(
        columns={"candidate": "runner_up", "votes": "runner_up_votes"}
    )

    out = totals.merge(first, on="commune_id").merge(second, on="commune_id")
    out["turnout"] = (out["voters"] / out["registered"] * 100).round(2)
    out["null_rate"] = (out["null_ballots"] / out["voters"] * 100).round(2)
    out["winner_share"] = (out["winner_votes"] / out["valid_votes"] * 100).round(2)
    out["margin"] = (
        (out["winner_votes"] - out["runner_up_votes"]) / out["valid_votes"] * 100
    ).round(2)
    return out.sort_values("commune_id")


def build_national(df: pd.DataFrame) -> pd.DataFrame:
    """National tally per candidate."""
    nat = df.groupby("candidate")["votes"].sum().sort_values(ascending=False)
    total = nat.sum()
    out = nat.reset_index()
    out["pct"] = (out["votes"] / total * 100).round(3)
    out["rank"] = range(1, len(out) + 1)
    return out


def build_region(df: pd.DataFrame, commune: pd.DataFrame) -> pd.DataFrame:
    """Per-region totals, turnout and regional winner."""
    reg_tot = (
        commune.groupby("region")
        .agg(
            communes=("commune_id", "nunique"),
            registered=("registered", "sum"),
            voters=("voters", "sum"),
            valid_votes=("valid_votes", "sum"),
            null_ballots=("null_ballots", "sum"),
        )
        .reset_index()
    )
    reg_tot["turnout"] = (reg_tot["voters"] / reg_tot["registered"] * 100).round(2)

    reg_cand = df.groupby(["region", "candidate"])["votes"].sum().reset_index()
    winners = reg_cand.sort_values("votes", ascending=False).groupby("region").nth(0)
    winners = winners[["region", "candidate"]].rename(columns={"candidate": "winner"})
    return reg_tot.merge(winners, on="region").sort_values("registered", ascending=False)


def to_dashboard_json(national, commune, region, long_df) -> dict:
    """Assemble the compact JSON payload embedded in the dashboard."""
    total_registered = int(commune["registered"].sum())
    total_voters = int(commune["voters"].sum())
    total_valid = int(commune["valid_votes"].sum())
    total_null = int(commune["null_ballots"].sum())

    kpis = {
        "registered": total_registered,
        "voters": total_voters,
        "valid_votes": total_valid,
        "null_ballots": total_null,
        "turnout": round(total_voters / total_registered * 100, 2),
        "candidates": int(national.shape[0]),
        "communes": int(commune.shape[0]),
        "regions": int(region.shape[0]),
        "stations": int(commune["polling_stations"].sum()),
        "stations_reported": int(commune["stations_reported"].sum()),
        "winner": national.iloc[0]["candidate"],
        "winner_pct": round(float(national.iloc[0]["pct"]), 2),
    }

    # Top candidates by commune (for tooltips), keep the leading 4.
    top_by_commune: dict[int, list] = {}
    for cid, grp in long_df.groupby("commune_id"):
        rows = grp.head(4)
        top_by_commune[int(cid)] = [
            {"candidate": r.candidate, "share": round(float(r.vote_share), 1)}
            for r in rows.itertuples()
        ]

    communes = []
    for r in commune.itertuples():
        communes.append(
            {
                "id": int(r.commune_id),
                "commune": r.commune,
                "department": r.department,
                "region": r.region,
                "registered": int(r.registered),
                "voters": int(r.voters),
                "valid_votes": int(r.valid_votes),
                "stations": int(r.polling_stations),
                "stations_reported": int(r.stations_reported),
                "turnout": float(r.turnout),
                "null_rate": float(r.null_rate),
                "winner": r.winner,
                "winner_share": float(r.winner_share),
                "runner_up": r.runner_up,
                "margin": float(r.margin),
                "top": top_by_commune[int(r.commune_id)],
            }
        )

    regions = [
        {
            "region": r.region,
            "communes": int(r.communes),
            "registered": int(r.registered),
            "voters": int(r.voters),
            "valid_votes": int(r.valid_votes),
            "turnout": float(r.turnout),
            "winner": r.winner,
        }
        for r in region.itertuples()
    ]

    national_list = [
        {"candidate": r.candidate, "votes": int(r.votes), "pct": float(r.pct), "rank": int(r.rank)}
        for r in national.itertuples()
    ]

    # Each region shows its own leading candidates: a national top 6 would hide
    # regional figures (e.g. Hassane Baraze Moussa, 11.6 % in Dosso).
    reg_cand = long_df.groupby(["region", "candidate"], as_index=False)["votes"].sum()
    reg_cand["share"] = reg_cand["votes"] / reg_cand.groupby("region")["votes"].transform("sum") * 100
    region_candidate = {}
    for reg, grp in reg_cand.groupby("region"):
        top = grp.nlargest(6, "votes")
        region_candidate[reg] = [
            {"candidate": r.candidate, "share": round(float(r.share), 2)} for r in top.itertuples()
        ] + [{"candidate": "Autres", "share": round(100 - float(top["share"].sum()), 2)}]

    return {
        "meta": {
            "title": "Niger — Élection présidentielle 2020 (1er tour)",
            "date": "27 décembre 2020",
            "source": "CENI Niger — compilation grlurton/resultats_election_niger_2020",
        },
        "kpis": kpis,
        "national": national_list,
        "communes": communes,
        "regions": regions,
        "region_candidate": region_candidate,
    }


def simplify_geojson(results_by_name: dict) -> dict:
    """Load commune polygons, round coordinates and attach the commune id."""
    geo = json.loads((RAW / "niger_communes.geojson").read_text())

    def rnd(coords):
        if isinstance(coords[0], (int, float)):
            return [round(coords[0], 4), round(coords[1], 4)]
        return [rnd(c) for c in coords]

    features = []
    for f in geo["features"]:
        name = str(f["properties"].get("NOM_COM", "")).strip().upper()
        cid = results_by_name.get(name)
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
        features.append(
            {
                "type": "Feature",
                "properties": {"name": name, "commune_id": cid},
                "geometry": f["geometry"],
            }
        )
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    df = load_results()

    long_df = build_long(df)
    commune = build_commune(df)
    national = build_national(df)
    region = build_region(df, commune)

    long_df.to_csv(OUT / "commune_candidate.csv", index=False)
    commune.to_csv(OUT / "commune_summary.csv", index=False)
    national.to_csv(OUT / "national_results.csv", index=False)
    region.to_csv(OUT / "region_summary.csv", index=False)

    payload = to_dashboard_json(national, commune, region, long_df)

    # Map commune name -> id so the geojson can join to results in the browser.
    name_to_id = {
        r.commune.strip().upper(): int(r.commune_id) for r in commune.itertuples()
    }
    payload["geojson"] = simplify_geojson(name_to_id)

    (OUT / "dashboard_data.json").write_text(json.dumps(payload, ensure_ascii=False))

    print("Processed datasets written to", OUT)
    print(f"  national_results.csv     {national.shape[0]:>4} rows")
    print(f"  commune_summary.csv      {commune.shape[0]:>4} rows")
    print(f"  region_summary.csv       {region.shape[0]:>4} rows")
    print(f"  commune_candidate.csv    {long_df.shape[0]:>4} rows")
    print(f"  dashboard_data.json      ({(OUT / 'dashboard_data.json').stat().st_size/1024:.0f} KB)")
    print(f"\nWinner: {payload['kpis']['winner']} ({payload['kpis']['winner_pct']}%)  "
          f"| turnout {payload['kpis']['turnout']}%")


if __name__ == "__main__":
    main()
