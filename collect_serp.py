import os
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import serpapi


LIMIT = 10

INPUT = Path("keywords.csv")
OUTPUT = Path("raw_serp_results.csv")

OUTPUT_COLUMNS = [
    "Query_ID",
    "Country",
    "Functional_cluster",
    "Keyword",
    "Rank",
    "SERP_page",
    "Title",
    "Host",
    "URL",
]

COUNTRIES = {
    "UK": ("London, England, United Kingdom", "uk", "en"),
    "Germany": ("Berlin, Germany", "de", "de"),
    "France": ("Paris, France", "fr", "fr"),
    "Italy": ("Rome, Italy", "it", "it"),
    "Spain": ("Madrid, Spain", "es", "es"),
    "Poland": ("Warsaw, Poland", "pl", "pl"),
    "Ukraine": ("Kyiv, Ukraine", "ua", "uk"),
}


def host(url):
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def save(rows):
    pd.DataFrame(rows, columns=OUTPUT_COLUMNS).to_csv(
        OUTPUT, sep=";", index=False, encoding="utf-8-sig"
    )


def main():
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        raise SystemExit('$env:SERPAPI_KEY="твій_ключ"')

    if not INPUT.exists():
        raise SystemExit("Не знайдено keywords.csv")

    keywords = pd.read_csv(
        INPUT, sep=None, engine="python", dtype=str, encoding="utf-8-sig"
    ).fillna("")

    required = {"Country", "Functional_cluster", "Representative_keyword"}
    missing = required - set(keywords.columns)
    if missing:
        raise SystemExit("Немає колонок: " + ", ".join(sorted(missing)))

    keywords = keywords[
        ~keywords["Representative_keyword"].str.strip().isin(["", "-", "–", "—"])
    ].reset_index(drop=True)

    keywords["Query_ID"] = range(1, len(keywords) + 1)

    query_map = {
        (
            row["Country"].strip(),
            row["Functional_cluster"].strip(),
            row["Representative_keyword"].strip(),
        ): str(row["Query_ID"])
        for _, row in keywords.iterrows()
    }

    rows = []
    done = set()

    if OUTPUT.exists():
        old = pd.read_csv(
            OUTPUT, sep=";", dtype=str, encoding="utf-8-sig"
        ).fillna("")

        if {"Country", "Functional_cluster", "Keyword", "Rank"} <= set(old.columns):
            old["Rank"] = pd.to_numeric(old["Rank"], errors="coerce")
            old = old[old["Rank"].between(1, LIMIT)].copy()
            old["Rank"] = old["Rank"].astype(int)

            old["Query_ID"] = [
                query_map.get(
                    (
                        row["Country"].strip(),
                        row["Functional_cluster"].strip(),
                        row["Keyword"].strip(),
                    ),
                    row.get("Query_ID", ""),
                )
                for _, row in old.iterrows()
            ]

            rows = old.reindex(columns=OUTPUT_COLUMNS, fill_value="").to_dict("records")
            done = set(
                zip(old["Country"], old["Functional_cluster"], old["Keyword"])
            )

    client = serpapi.Client(api_key=api_key, timeout=60)

    for _, item in keywords.iterrows():
        query_id = str(item["Query_ID"])
        country = item["Country"].strip()
        cluster = item["Functional_cluster"].strip()
        keyword = item["Representative_keyword"].strip()
        query_key = (country, cluster, keyword)

        if query_key in done:
            print(f"SKIP: {keyword}")
            continue

        if country not in COUNTRIES:
            print(f"SKIP: невідома країна {country}")
            continue

        location, gl, hl = COUNTRIES[country]
        print(f"Збір: {query_id} | {country} | {keyword}")

        try:
            data = client.search({
                "engine": "google_light",
                "q": keyword,
                "location": location,
                "gl": gl,
                "hl": hl,
                "device": "desktop",
                "start": 0,
            })

            organic = data.get("organic_results", [])[:LIMIT]
            found = []

            for rank, result in enumerate(organic, start=1):
                url = str(result.get("link", "")).strip()

                found.append({
                    "Query_ID": query_id,
                    "Country": country,
                    "Functional_cluster": cluster,
                    "Keyword": keyword,
                    "Rank": rank,
                    "SERP_page": 1,
                    "Title": str(result.get("title", "")).strip(),
                    "Host": host(url),
                    "URL": url,
                })

            rows.extend(found)
            save(rows)
            print(f"Отримано: {len(found)}")

        except Exception as error:
            print(f"ERROR: {error}")

    print(f"Готово: {OUTPUT.resolve()}")


if __name__ == "__main__":
    main()
