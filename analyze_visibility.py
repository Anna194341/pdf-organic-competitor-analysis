import argparse
from pathlib import Path

import pandas as pd
import tldextract


DEFAULT_INPUT = Path("raw_serp_results.csv")
DEFAULT_OUTPUT = Path("serp_visibility.csv")
COUNTRY_ORDER = [
    "UK",
    "Germany",
    "France",
    "Italy",
    "Spain",
    "Poland",
    "Ukraine",
]

extract = tldextract.TLDExtract(suffix_list_urls=())


def root_domain(host):
    part = extract(str(host).strip().lower())
    if not part.domain:
        return ""
    return f"{part.domain}.{part.suffix}" if part.suffix else part.domain


def calculate_visibility(data, limit=10, excluded_domains=None):
    required = {"Query_ID", "Country", "Rank", "Host"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))

    data = data.copy()
    data["Rank"] = pd.to_numeric(data["Rank"], errors="coerce")
    data = data[data["Rank"].between(1, limit)].copy()
    data["Root_domain"] = data["Host"].map(root_domain)
    data = data[data["Root_domain"] != ""]

    if data.empty:
        raise ValueError("No valid SERP rows found")

    query_counts = data.groupby("Country")["Query_ID"].nunique()
    total_queries = data[["Country", "Query_ID"]].drop_duplicates().shape[0]

    if excluded_domains:
        data = data[~data["Root_domain"].isin(excluded_domains)]

    if data.empty:
        raise ValueError("No domains remain after applying exclusions")

    best_positions = (
        data.groupby(
            ["Country", "Query_ID", "Root_domain"], as_index=False
        )["Rank"]
        .min()
    )
    best_positions["Score"] = (
        limit + 1 - best_positions["Rank"]
    ) / limit

    country_scores = (
        best_positions.groupby(["Root_domain", "Country"], as_index=False)[
            "Score"
        ]
        .sum()
        .rename(columns={"Score": "Country_score"})
    )
    country_scores["Visibility"] = country_scores.apply(
        lambda row: row["Country_score"] / query_counts[row["Country"]],
        axis=1,
    )

    country_table = country_scores.pivot(
        index="Root_domain",
        columns="Country",
        values="Visibility",
    ).fillna(0)

    available_countries = [
        country for country in COUNTRY_ORDER if country in country_table.columns
    ]
    other_countries = sorted(
        set(country_table.columns) - set(available_countries)
    )
    country_table = country_table[available_countries + other_countries]

    overall = best_positions.groupby("Root_domain", as_index=False).agg(
        Overall_score=("Score", "sum"),
        Queries_covered=("Query_ID", "size"),
        Average_best_rank=("Rank", "mean"),
    )
    overall["Overall_visibility"] = overall["Overall_score"] / total_queries
    overall["Coverage_rate"] = overall["Queries_covered"] / total_queries
    overall = overall.drop(columns="Overall_score")

    result = overall.merge(
        country_table.reset_index(), on="Root_domain", how="left"
    )
    result["Rank"] = (
        result["Overall_visibility"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    result = result.sort_values(
        ["Overall_visibility", "Queries_covered", "Average_best_rank"],
        ascending=[False, False, True],
    )

    columns = (
        ["Rank", "Root_domain"]
        + available_countries
        + other_countries
        + [
            "Overall_visibility",
            "Queries_covered",
            "Coverage_rate",
            "Average_best_rank",
        ]
    )
    result = result[columns]

    score_columns = (
        available_countries
        + other_countries
        + ["Overall_visibility", "Coverage_rate"]
    )
    result[score_columns] = result[score_columns].round(4)
    result["Average_best_rank"] = result["Average_best_rank"].round(2)
    return result


def parse_args():
    parser = argparse.ArgumentParser(
        description="Calculate rank-weighted SERP visibility by domain."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument(
        "--exclude",
        type=Path,
        default=None,
        help="Optional text file with one excluded root domain per line.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.input.exists():
        raise SystemExit(f"File not found: {args.input}")
    if args.limit < 1:
        raise SystemExit("--limit must be at least 1")

    data = pd.read_csv(
        args.input,
        sep=None,
        engine="python",
        dtype=str,
        encoding="utf-8-sig",
    ).fillna("")
    excluded_domains = set()
    if args.exclude:
        if not args.exclude.exists():
            raise SystemExit(f"File not found: {args.exclude}")
        excluded_domains = {
            line.strip().lower()
            for line in args.exclude.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }

    result = calculate_visibility(
        data,
        limit=args.limit,
        excluded_domains=excluded_domains,
    )
    result.to_csv(
        args.output,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print(result.head(10).to_string(index=False))
    print(f"Saved: {args.output.resolve()}")


if __name__ == "__main__":
    main()
