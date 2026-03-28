from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import pyreadstat

from src.utils.table1_common import (
    ensure_parent,
    normalize_numeric_key,
    normalize_string_key,
    preview_from_long,
    summarize_long,
)


LOGGER = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_2010_DIR = PROJECT_ROOT / "data" / "raw" / "enut_2010" / "extracted"
OUT_LONG = PROJECT_ROOT / "data" / "processed" / "table1_2010_long.csv"
OUT_PREVIEW = PROJECT_ROOT / "outputs" / "tables" / "table1_2010_preview.csv"

FILE_200 = "02_CAPITULO_200.sav"
FILE_600 = "06_CAPITULO_600.sav"
WEIGHT_COL = "FAC500"


def find_single(pattern: str) -> Path:
    matches = sorted(RAW_2010_DIR.rglob(pattern)) if RAW_2010_DIR.exists() else []
    if not matches:
        raise FileNotFoundError(f"No se encontro {pattern} en {RAW_2010_DIR}")
    return matches[0]


def to_minutes(hours: pd.Series, minutes: pd.Series) -> pd.Series:
    h = pd.to_numeric(hours, errors="coerce").fillna(0)
    m = pd.to_numeric(minutes, errors="coerce").fillna(0)
    return h * 60 + m


def load_profile_2010() -> pd.DataFrame:
    profile_path = find_single(FILE_200)
    profile, _ = pyreadstat.read_sav(
        profile_path,
        usecols=["CONGLOMERADO", "NSELV", "HOGAR", "P200_ID", "P204", "AREA"],
    )
    profile["CONGLOMERADO"] = normalize_string_key(profile["CONGLOMERADO"]).str.zfill(5)
    profile["NSELV"] = normalize_string_key(profile["NSELV"]).str.zfill(3)
    profile["HOGAR"] = normalize_numeric_key(profile["HOGAR"])
    profile["person_no"] = normalize_numeric_key(profile["P200_ID"])
    profile["sex"] = pd.to_numeric(profile["P204"], errors="coerce").map({1.0: "Hombre", 2.0: "Mujer"})
    profile["area_group"] = pd.to_numeric(profile["AREA"], errors="coerce").map({1.0: "Urbano", 2.0: "Rural"})
    return profile[["CONGLOMERADO", "NSELV", "HOGAR", "person_no", "sex", "area_group"]].drop_duplicates()


def load_commute_2010() -> pd.DataFrame:
    commute_path = find_single(FILE_600)
    LOGGER.info("Modulo 600 de 2010: %s", commute_path)
    cols = [
        "CONGLOMERADO",
        "NSELV",
        "HOGAR",
        "P600_A",
        "AREA",
        WEIGHT_COL,
        "P603",
        "P604",
        "P605_1",
        "P605_2",
        "P605_3",
        "P605_4",
        "P605_5",
        "P605_6",
        "P605_7",
        "P605_8",
        "P605_9",
        "P605_10",
        "P605_11",
        "P610_L_V_H",
        "P610_L_V_M",
        "P610_S_D_H",
        "P610_S_D_M",
        "P613_LV_H",
        "P613_LV_M",
        "P613_SD_H",
        "P613_SD_M",
    ]
    df, _ = pyreadstat.read_sav(commute_path, usecols=cols)
    df["CONGLOMERADO"] = normalize_string_key(df["CONGLOMERADO"]).str.zfill(5)
    df["NSELV"] = normalize_string_key(df["NSELV"]).str.zfill(3)
    df["HOGAR"] = normalize_numeric_key(df["HOGAR"])
    df["person_no"] = normalize_numeric_key(df["P600_A"])

    primary_weekday = to_minutes(df["P610_L_V_H"], df["P610_L_V_M"])
    primary_weekend = to_minutes(df["P610_S_D_H"], df["P610_S_D_M"])
    secondary_weekday = to_minutes(df["P613_LV_H"], df["P613_LV_M"])
    secondary_weekend = to_minutes(df["P613_SD_H"], df["P613_SD_M"])

    # En 2010 el modulo 600 reporta L-V y S-D agregados; para compararlo con el paper
    # lo convertimos a promedio diario dividiendo entre 5 y 2, respectivamente.
    df["commute_weekday_minutes"] = (primary_weekday + secondary_weekday) / 5.0
    df["commute_weekend_minutes"] = (primary_weekend + secondary_weekend) / 2.0
    df["commute_weekday_hours"] = df["commute_weekday_minutes"] / 60.0
    df["commute_weekend_hours"] = df["commute_weekend_minutes"] / 60.0

    worker_mask = pd.Series(False, index=df.index)
    for col in ["P603", "P604", "P605_1", "P605_2", "P605_3", "P605_4", "P605_5", "P605_6", "P605_7", "P605_8", "P605_9", "P605_10", "P605_11"]:
        worker_mask = worker_mask | pd.to_numeric(df[col], errors="coerce").eq(1)
    df["is_worker"] = worker_mask
    LOGGER.info("2010 ocupados identificados: %s", int(df["is_worker"].sum()))

    # 2010 already stores weekday/weekend transport directly in the labor module.
    # We use the reported L-V and S-D measures as given; they are not separable by day.
    return df[
        [
            "CONGLOMERADO",
            "NSELV",
            "HOGAR",
            "person_no",
            "AREA",
            WEIGHT_COL,
            "is_worker",
            "commute_weekday_minutes",
            "commute_weekend_minutes",
            "commute_weekday_hours",
            "commute_weekend_hours",
        ]
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    LOGGER.warning(
        "2010 usa P610/P613 (L-V y S-D) directamente. El componente weekend no esta separado en sabado y domingo individual."
    )

    commute = load_commute_2010()
    profile = load_profile_2010()
    df = commute.merge(profile, on=["CONGLOMERADO", "NSELV", "HOGAR", "person_no"], how="left")
    LOGGER.info("Base 2010 luego del join de perfil: %s filas", len(df))

    df = df[df["is_worker"]].copy()
    LOGGER.info("Base 2010 workers only: %s filas", len(df))

    value_map = {
        "weekday": "commute_weekday_minutes",
        "weekend": "commute_weekend_minutes",
    }

    # El Cuadro 1 reporta el tiempo diario promedio entre quienes si se desplazaron.
    df.loc[df["commute_weekday_minutes"] <= 0, "commute_weekday_minutes"] = pd.NA
    df.loc[df["commute_weekend_minutes"] <= 0, "commute_weekend_minutes"] = pd.NA
    long_df = summarize_long(df, 2010, value_map, WEIGHT_COL)

    ensure_parent(OUT_LONG)
    long_df.to_csv(OUT_LONG, index=False, encoding="utf-8")

    preview = preview_from_long(long_df)
    ensure_parent(OUT_PREVIEW)
    preview.to_csv(OUT_PREVIEW, index=False, encoding="utf-8")

    print(f"Filas table1_2010_long: {len(long_df)}")
    print(preview.to_string(index=False))
    LOGGER.info("Base larga 2010 guardada en: %s", OUT_LONG)
    LOGGER.info("Preview 2010 guardado en: %s", OUT_PREVIEW)


if __name__ == "__main__":
    main()
