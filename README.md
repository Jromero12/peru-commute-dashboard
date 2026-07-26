# Peru Commute Dashboard

A reproducible analysis and interactive dashboard for understanding commuting time in Peru, based on ENUT 2010 and 2024 microdata.

The project independently replicates selected results from BCRP Working Paper DT 009-2025 and turns analytical outputs into an explorable decision-support tool.

## The decision question

How has commuting time changed in Peru, and how do those patterns differ by sex, area, age, region, education, economic sector, and income decile?

Making those differences visible can support better questions about transport, territorial development, labor markets, care burdens, and quality of life. The dashboard informs judgment; it does not establish causal effects or prescribe policy by itself.

## What this repository contains

- A clean public version of the replication workflow.
- A person-level analytical cube for dashboarding: `data/processed/commute_cube_person.csv`.
- Replicated Table 1 outputs for 2010 and 2024.
- A Streamlit application for interactive exploration.
- A data dictionary, harmonization matrix, and source-variable inventory.

## Data and reproducibility

This public repository includes the processed analytical outputs needed for the dashboard and the main reported indicators. Raw ENUT files are not redistributed.

To rerun the full pipeline, obtain legitimate access to the original ENUT 2010 and 2024 files and place them in the folder structure expected by the scripts under `src/`.

## Main files

- `app.py`: Streamlit dashboard.
- `data/processed/commute_cube_person.csv`: person-level analytical cube.
- `outputs/tables/table1_replicated.csv`: replicated Table 1 summary.
- `outputs/tables/commute_cube_data_dictionary.csv`: data dictionary.
- `outputs/tables/commute_cube_harmonization_matrix.csv`: 2010/2024 harmonization rules.
- `outputs/tables/commute_cube_variable_inventory.csv`: source-variable inventory.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Rebuild selected outputs

These scripts require local access to the ENUT raw files and supporting documents.

```bash
python -m src.build_table1_2010
python -m src.build_table1_2024
python -m src.consolidate_table1
python -m src.build_commute_cube_person
```

## Dashboard indicators

The dashboard uses weighted helper fields included in `commute_cube_person.csv`:

- `weekday_weight_num`
- `weekday_weight_den`
- `weekend_weight_num`
- `weekend_weight_den`

Weighted averages can be reproduced in Excel, Streamlit, or BI tools:

```text
weekday average hours = SUM(weekday_weight_num) / SUM(weekday_weight_den)
weekend average hours = SUM(weekend_weight_num) / SUM(weekend_weight_den)
```

## Interpretation limits

Results depend on survey design, variable harmonization, weighting choices, and differences between the 2010 and 2024 instruments. Review the harmonization matrix and data dictionary before drawing conclusions. Descriptive differences should not be read as causal estimates.

## Citation context

This is an independent replication and visualization exercise based on BCRP Working Paper DT 009-2025 on commuting time in Peru.

## License

No open-source license has been assigned yet. Until one is added, the repository remains publicly viewable but does not grant general reuse rights.
