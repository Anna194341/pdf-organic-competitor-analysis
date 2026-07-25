from pathlib import Path

import pandas as pd
import tldextract


INPUT = Path("raw_serp_results.csv")
OUTPUT = Path("competitors_summary.csv")

extract = tldextract.TLDExtract(suffix_list_urls=())


def root_domain(host):
    part = extract(str(host).strip().lower())
    if not part.domain:
        return ""
    return f"{part.domain}.{part.suffix}" if part.suffix else part.domain


def join_unique(values):
    items = {str(value).strip() for value in values if str(value).strip()}
    return ", ".join(sorted(items))


def main():
    if not INPUT.exists():
        raise SystemExit(f"Не знайдено {INPUT}")

    data = pd.read_csv(
        INPUT,
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
    ).fillna("")

    required = {
        "Query_ID",
        "Country",
        "Functional_cluster",
        "Rank",
        "Title",
        "Host",
        "URL",
    }

    missing = required - set(data.columns)
    if missing:
        raise SystemExit("Немає колонок: " + ", ".join(sorted(missing)))

    data["Rank"] = pd.to_numeric(data["Rank"], errors="coerce")
    data = data.dropna(subset=["Rank"]).copy()

    data["Root_domain"] = data["Host"].map(root_domain)
    data = data[data["Root_domain"] != ""]
    data = data.sort_values(["Root_domain", "Rank"])

    summary = (
        data.groupby("Root_domain", as_index=False)
        .agg(
            Appearances=("Root_domain", "size"),
            Unique_keywords=("Query_ID", "nunique"),
            Countries_count=("Country", "nunique"),
            Best_rank=("Rank", "min"),
            Average_rank=("Rank", "mean"),
            Countries=("Country", join_unique),
            Clusters=("Functional_cluster", join_unique),
            Hosts=("Host", join_unique),
            Example_title=("Title", "first"),
            Example_URL=("URL", "first"),
        )
        .sort_values(
            ["Unique_keywords", "Appearances", "Best_rank"],
            ascending=[False, False, True],
        )
    )

    summary["Average_rank"] = summary["Average_rank"].round(2)

    summary.to_csv(
        OUTPUT,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print(f"Готово: {OUTPUT.resolve()}")


if __name__ == "__main__":
    main()
