from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.utils.table1_common import (
    ensure_parent,
    normalize_numeric_key,
    preview_from_long,
    summarize_long,
)


LOGGER = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_2024_DIR = PROJECT_ROOT / "data" / "raw" / "enut_2024" / "extracted"
MASTER_PATH = PROJECT_ROOT / "outputs" / "tables" / "maestro_cautal_enut2024.xlsx"
OUT_LONG = PROJECT_ROOT / "data" / "processed" / "table1_2024_long.csv"
OUT_LONG_ALL = PROJECT_ROOT / "data" / "processed" / "table1_2024_long_all_persons.csv"
OUT_PREVIEW = PROJECT_ROOT / "outputs" / "tables" / "table1_2024_preview.csv"

DIARY_PATTERN = "V_ENUT2024_600.dta"
PROFILE_PATTERN = "V_ENUT2024_200.dta"
LABOR_PATTERN = "V_ENUT2024_700_800_900.dta"
KEY_COLS = ["ID", "P201"]
WEIGHT_COL = "FACTORFINAL"


def find_single(pattern: str) -> Path:
    matches = sorted(RAW_2024_DIR.rglob(pattern)) if RAW_2024_DIR.exists() else []
    if not matches:
        raise FileNotFoundError(f"No se encontro {pattern} en {RAW_2024_DIR}")
    return matches[0]


def normalize_activity_code(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    out = pd.Series(pd.NA, index=series.index, dtype="string")
    mask = numeric.notna()
    if mask.any():
        out.loc[mask] = numeric.loc[mask].round(0).astype("Int64").astype("string")
    return out


def detect_workers_2024() -> pd.DataFrame:
    labor_path = find_single(LABOR_PATTERN)
    labor = pd.read_stata(labor_path, convert_categoricals=False)
    for col in KEY_COLS:
        labor[col] = normalize_numeric_key(labor[col])

    worker_cols = [col for col in ["P703", "P704", "P705", "P706_1", "P706_2", "P706_3", "P706_4", "P706_5", "P706_6"] if col in labor.columns]
    if not worker_cols:
        LOGGER.warning("No se identificaron columnas robustas de ocupacion en 2024.")
        return pd.DataFrame(columns=KEY_COLS + ["is_worker"])

    worker_mask = pd.Series(False, index=labor.index)
    for col in worker_cols:
        worker_mask = worker_mask | pd.to_numeric(labor[col], errors="coerce").eq(1)

    workers = labor.loc[:, KEY_COLS].copy()
    workers["is_worker"] = worker_mask
    workers = workers.groupby(KEY_COLS, dropna=False, as_index=False)["is_worker"].max()
    LOGGER.info("2024 ocupados identificados: %s", int(workers["is_worker"].sum()))
    return workers


def load_profile_2024() -> pd.DataFrame:
    profile_path = find_single(PROFILE_PATTERN)
    profile = pd.read_stata(profile_path, convert_categoricals=False, columns=["ID", "P201", "P204", "AREA", "FACTORFINAL"])
    for col in KEY_COLS:
        profile[col] = normalize_numeric_key(profile[col])

    profile = profile.rename(columns={"P204": "sex_code"})
    profile["sex"] = profile["sex_code"].map({1.0: "Hombre", 2.0: "Mujer"})
    profile["area_group"] = pd.to_numeric(profile["AREA"], errors="coerce").map({1.0: "Urbano", 2.0: "Rural"})
    profile = profile.drop_duplicates(subset=KEY_COLS)
    return profile[KEY_COLS + ["sex", "area_group", WEIGHT_COL]]


def load_diary_person_2024() -> pd.DataFrame:
    diary_path = find_single(DIARY_PATTERN)
    LOGGER.info("Diario 2024: %s", diary_path)
    diary = pd.read_stata(
        diary_path,
        convert_categoricals=False,
        columns=KEY_COLS + ["P600_DSEM_ACT1", "P600_SAB_ACT1", "P600_DOM_ACT1"],
    )
    for col in KEY_COLS:
        diary[col] = normalize_numeric_key(diary[col])

    master = pd.read_excel(MASTER_PATH, sheet_name="cautal_codes", dtype={"code": "string"})
    commute_codes = set(
        master.loc[
            master["is_commute_work"].astype("string").str.lower().eq("true"),
            "code",
        ].astype("string").str.strip()
    )
    if not commute_codes:
        raise ValueError("No se encontro codigo de transporte al trabajo en maestro CAUTAL.")
    LOGGER.info("Codigos de transporte al trabajo 2024: %s", sorted(commute_codes))

    for src_col, out_col in [
        ("P600_DSEM_ACT1", "weekday_flag"),
        ("P600_SAB_ACT1", "saturday_flag"),
        ("P600_DOM_ACT1", "sunday_flag"),
    ]:
        diary[out_col] = normalize_activity_code(diary[src_col]).isin(commute_codes).astype(int)

    person = (
        diary.groupby(KEY_COLS, dropna=False, as_index=False)[["weekday_flag", "saturday_flag", "sunday_flag"]]
        .sum()
    )
    person["commute_weekday_minutes"] = person["weekday_flag"] * 10
    person["commute_saturday_minutes"] = person["saturday_flag"] * 10
    person["commute_sunday_minutes"] = person["sunday_flag"] * 10
    weekend_positive_days = (
        (person["commute_saturday_minutes"] > 0).astype(int)
        + (person["commute_sunday_minutes"] > 0).astype(int)
    )
    person["commute_weekend_minutes"] = 0.0
    positive_weekend = weekend_positive_days > 0
    person.loc[positive_weekend, "commute_weekend_minutes"] = (
        person.loc[positive_weekend, "commute_saturday_minutes"]
        + person.loc[positive_weekend, "commute_sunday_minutes"]
    ) / weekend_positive_days.loc[positive_weekend]
    person["commute_weekday_hours"] = person["commute_weekday_minutes"] / 60.0
    person["commute_weekend_hours"] = person["commute_weekend_minutes"] / 60.0
    return person


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    diary_person = load_diary_person_2024()
    profile = load_profile_2024()
    workers = detect_workers_2024()

    df = diary_person.merge(profile, on=KEY_COLS, how="left")
    LOGGER.info("Base 2024 persona-diario con perfil: %s filas", len(df))

    if not workers.empty:
        df = df.merge(workers, on=KEY_COLS, how="left")
        df["is_worker"] = df["is_worker"].fillna(False)
        workers_only = df[df["is_worker"]].copy()
        LOGGER.info("Base 2024 workers only: %s filas", len(workers_only))
    else:
        df["is_worker"] = False
        workers_only = df.copy()
        LOGGER.warning("No se pudo identificar ocupados en 2024; se deja base principal como all persons.")

    value_map = {
        "weekday": "commute_weekday_minutes",
        "weekend": "commute_weekend_minutes",
    }

    # El Cuadro 1 del paper reporta tiempo promedio diario entre quienes si se desplazaron
    # en ese bloque temporal; por eso los ceros se excluyen del promedio por day_group.
    for frame in [df, workers_only]:
        frame.loc[frame["commute_weekday_minutes"] <= 0, "commute_weekday_minutes"] = pd.NA
        frame.loc[frame["commute_weekend_minutes"] <= 0, "commute_weekend_minutes"] = pd.NA

    long_all = summarize_long(df, 2024, value_map, WEIGHT_COL)
    main_source = workers_only if workers_only["is_worker"].any() else df
    long_workers = summarize_long(main_source, 2024, value_map, WEIGHT_COL)

    ensure_parent(OUT_LONG)
    long_workers.to_csv(OUT_LONG, index=False, encoding="utf-8")
    long_all.to_csv(OUT_LONG_ALL, index=False, encoding="utf-8")

    preview = preview_from_long(long_workers)
    ensure_parent(OUT_PREVIEW)
    preview.to_csv(OUT_PREVIEW, index=False, encoding="utf-8")

    print(f"Filas table1_2024_long: {len(long_workers)}")
    print(preview.to_string(index=False))
    LOGGER.info("Base larga 2024 guardada en: %s", OUT_LONG)
    LOGGER.info("Base larga 2024 all persons guardada en: %s", OUT_LONG_ALL)
    LOGGER.info("Preview 2024 guardado en: %s", OUT_PREVIEW)


if __name__ == "__main__":
    main()
