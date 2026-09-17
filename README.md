# PDF Tools Search Landscape Analysis

This project compares the search visibility of PDF-tool websites across seven European markets. I used a multilingual keyword set and SerpApi to collect Google results, then normalised domains and calculated a rank-weighted visibility score.

The automated organic-search pipeline is the technical core of the repository. The original analysis workbooks are also included so the intermediate calculations, manual classification and connection between source data and conclusions can be reviewed.

The complete research narrative is available in the [Ukrainian-language PDF report](analysis/report.pdf). It covers the methodology, organic and PPC findings, competitor funnels, country priorities and final recommendations.

## Dataset and approach

- 44 representative search queries across 7 functional clusters
- 7 countries: UK, Germany, France, Italy, Spain, Poland and Ukraine
- up to 10 organic results per query
- 425 result rows in the analysed snapshot

The workflow is split into three scripts:

1. `collect_serp.py` collects and safely resumes Google SERP requests.
2. `process_serp.py` normalises hosts to root domains and builds a competitor summary.
3. `analyze_visibility.py` calculates country-level and overall visibility.

## Organic search results

For each domain and query, the best observed position receives this score:

```text
score = (11 - best_rank) / 10
```

Position 1 receives `1.0`, position 10 receives `0.1`, and a missing domain receives `0`. The final visibility value is the mean across all country-query pairs. I first calculated this metric in Google Sheets and later moved it to Python so the result could be reproduced from the raw SERP data.

| Rank | Domain | Visibility | Query coverage | Average best rank |
|---:|---|---:|---:|---:|
| 1 | ilovepdf.com | 89.8% | 95.5% | 1.60 |
| 2 | smallpdf.com | 65.2% | 90.9% | 3.82 |
| 3 | adobe.com | 64.1% | 86.4% | 3.58 |
| 4 | pdf24.org | 47.7% | 68.2% | 4.00 |
| 5 | canva.com | 22.3% | 45.5% | 6.10 |

iLovePDF was the only domain with both near-complete query coverage and consistently high positions. The country-level output also shows regional differences: for example, PDF24 was substantially stronger in Germany than in the UK.

The complete top-10 snapshot is in [`data/serp_visibility_top10.csv`](data/serp_visibility_top10.csv).

### 12-month organic traffic estimate

As a complementary check, I compared third-party organic-traffic estimates for the five leading specialised PDF domains in the UK and Ukraine. This is a different metric from SERP visibility: it estimates traffic for the competitors selected in the original research rather than measuring their coverage of the 44-query sample.

![Original spreadsheet chart: top five competitors by estimated organic traffic](assets/organic_traffic_top5.png)

The chart is exported from the original analysis spreadsheet. It shows iLovePDF maintaining a large lead throughout the period, with Smallpdf consistently in second place.

## Supplementary PPC analysis

I also reviewed estimated UK paid-search budgets and the conversion funnels of five active PDF-tool competitors. This part was based on manually collected third-party estimates, so it is presented as supporting market context rather than as part of the automated pipeline.

![Original spreadsheet chart: estimated UK PPC budget by competitor](assets/ppc_budget_dynamic_uk.png)

- The combined monthly estimate grew from **£584.9K** in June 2025 to **£3.276M** in May 2026 — about **5.6×**.
- The period peaked at **£4.622M** in December 2025.
- `pdfsmart.com` remained the largest advertiser in May 2026, while `files-editor.com` and `pdfhelp.com` had the strongest recent growth.

| Competitor | May 2026 estimate | Recent 3M momentum* |
|---|---:|---:|
| pdfsmart.com | £1.100M | −34% |
| files-editor.com | £877K | +75% |
| pdfhelp.com | £498K | +1,691% |
| pdfguru.com | £404K | −44% |
| thebestpdf.com | £397K | −30% |

`PDF to Word` was the most common acquisition cluster. All five reviewed funnels followed a similar path: tool landing page → file upload → processing → result preview → plan selection/payment → download. In most cases, the paywall appeared only after processing, when the user had already invested effort.

The monthly figures are available in [`data/ppc_uk_budget_12m.csv`](data/ppc_uk_budget_12m.csv). They are directional third-party estimates, not verified advertiser spend.

\* Recent momentum compares the average of March–May 2026 with the average of December 2025–February 2026.

## Analysis workbooks

The repository includes Excel exports of the original Google Sheets. They retain the formulas, intermediate tables, hyperlinks and charts used during the research and can also be imported back into Google Sheets.

| Workbook | What it contains |
|---|---|
| [`analysis/organic_search_analysis.xlsx`](analysis/organic_search_analysis.xlsx) | Keyword selection, collected SERP results, candidate pool, rank-weighted visibility calculations, 12-month traffic comparison, summary and funnel review |
| [`analysis/ppc_competitor_analysis.xlsx`](analysis/ppc_competitor_analysis.xlsx) | Country-level competitor tables, UK 12-month dynamics, recent-momentum calculations, PPC keyword clusters and manually reviewed funnels |

The compact CSV files in `data/` are convenient review outputs; the workbooks show how those conclusions were formed.

## Repository contents

| File | Purpose |
|---|---|
| `keywords.csv` | Multilingual query set and functional clusters |
| `collect_serp.py` | Collects the first 10 organic results through SerpApi |
| `process_serp.py` | Creates a root-domain competitor summary |
| `analyze_visibility.py` | Calculates rank-weighted visibility |
| `excluded_domains.txt` | Optional manual relevance exclusions used for the portfolio snapshot |
| `analysis/` | Original calculation workbooks exported from Google Sheets |
| `report/pdf_tools_search_analysis_uk.pdf` | Full 12-page report in Ukrainian |
| `data/` | Compact derived organic and PPC outputs |
| `assets/` | Charts exported from the original analysis spreadsheets |

Raw SERP results are not committed because they are time-sensitive and can be recreated with the collection script.

## Run the organic pipeline

```bash
python -m venv .venv
```

Install the dependencies and set a SerpApi key:

```bash
pip install -r requirements.txt
export SERPAPI_KEY="your_key"  # macOS/Linux
```

On Windows PowerShell, use `$env:SERPAPI_KEY="your_key"` instead.

```bash
python collect_serp.py
python process_serp.py
python analyze_visibility.py --exclude excluded_domains.txt
```

The scripts create `raw_serp_results.csv`, `competitors_summary.csv` and `serp_visibility.csv`. The exclusions are optional; omit the argument to analyse every observed domain.

## Limitations

- The query set is representative rather than exhaustive, and only the first 10 organic results are collected.
- Search results change over time and can vary by location, device and personalisation.
- Manual relevance exclusions affect the final competitor ranking and are recorded in the repository for transparency.
- PPC budgets are estimates from third-party tools; funnel observations represent a point-in-time manual review.

The included outputs are fixed project snapshots, so re-running the organic pipeline may produce different rankings.
