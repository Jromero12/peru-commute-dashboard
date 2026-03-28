# peru-commute-dashboard

Replication and interactive dashboard for selected results from BCRP Working Paper DT 009-2025, using ENUT 2010 and 2024 microdata processed in Python.

## What this repo contains

- A clean public version of the replication workflow.
- A person-level analytical cube for dashboarding: `data/processed/commute_cube_person.csv`.
- Replicated Table 1 outputs for 2010 and 2024.
- A Streamlit app to explore commute times by sex, area, age, region, education, sector and income decile.

## Important note on data

This public repo includes processed analytical outputs needed for the dashboard and for reproducing the main reported indicators.
Raw ENUT files are not bundled here.

If you want to rerun the full pipeline from raw files, you need local access to the original ENUT 2010 and ENUT 2024 files in the folder structure expected by the scripts under `src/`.

## Main files

- `app.py`: Streamlit dashboard.
- `data/processed/commute_cube_person.csv`: person-level analytical cube.
- `outputs/tables/table1_replicated.csv`: replicated Table 1 summary.
- `outputs/tables/commute_cube_data_dictionary.csv`: data dictionary.
- `outputs/tables/commute_cube_harmonization_matrix.csv`: 2010/2024 harmonization rules.
- `outputs/tables/commute_cube_variable_inventory.csv`: source variable inventory.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Rebuild selected analytical outputs

These scripts are kept for transparency and reproducibility.
They require local access to the ENUT raw files and supporting documents.

```bash
python -m src.build_table1_2010
python -m src.build_table1_2024
python -m src.consolidate_table1
python -m src.build_commute_cube_person
```

## Dashboard indicators

The dashboard uses weighted helper fields already included in `commute_cube_person.csv`:

- `weekday_weight_num`
- `weekday_weight_den`
- `weekend_weight_num`
- `weekend_weight_den`

These fields make it easy to reproduce weighted average commute time in Excel, Streamlit, or BI tools:

```text
weekday average hours = SUM(weekday_weight_num) / SUM(weekday_weight_den)
weekend average hours = SUM(weekend_weight_num) / SUM(weekend_weight_den)
```

## Citation context

This project is an independent replication and visualization exercise based on BCRP Working Paper DT 009-2025 on commuting time in Peru.

## License

Add the license you prefer before publishing publicly.
