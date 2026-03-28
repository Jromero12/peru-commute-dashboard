from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

from src.utils.table1_common import ensure_parent, normalize_numeric_key, normalize_string_key


LOGGER = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_2024_DIR = PROJECT_ROOT / "data" / "raw" / "enut_2024" / "extracted"
RAW_2010_DIR = PROJECT_ROOT / "data" / "raw" / "enut_2010" / "extracted"
MASTER_PATH = PROJECT_ROOT / "outputs" / "tables" / "maestro_cautal_enut2024.xlsx"

OUT_CSV = PROJECT_ROOT / "data" / "processed" / "commute_cube_person.csv"
OUT_PARQUET = PROJECT_ROOT / "data" / "processed" / "commute_cube_person.parquet"
OUT_INVENTORY = PROJECT_ROOT / "outputs" / "tables" / "commute_cube_variable_inventory.csv"
OUT_MATRIX = PROJECT_ROOT / "outputs" / "tables" / "commute_cube_harmonization_matrix.csv"
OUT_DICT = PROJECT_ROOT / "outputs" / "tables" / "commute_cube_data_dictionary.csv"

YEAR_2024_FILES = {
    "profile": "V_ENUT2024_200.dta",
    "labor": "V_ENUT2024_700_800_900.dta",
    "diary": "V_ENUT2024_600.dta",
}
YEAR_2010_FILES = {
    "profile": "02_CAPITULO_200.sav",
    "labor": "06_CAPITULO_600.sav",
}


def find_single(root: Path, pattern: str) -> Path:
    matches = sorted(root.rglob(pattern)) if root.exists() else []
    if not matches:
        raise FileNotFoundError(f"No se encontro {pattern} en {root}")
    return matches[0]


def first_non_null(series: pd.Series):
    non_null = series.dropna()
    if non_null.empty:
        return pd.NA
    return non_null.iloc[0]


def build_age_group(age_series: pd.Series) -> pd.Series:
    age = pd.to_numeric(age_series, errors="coerce")
    bins = [12, 18, 25, 35, 45, 55, 65, np.inf]
    labels = ["12-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    return pd.cut(age, bins=bins, right=False, labels=labels)


def harmonize_education_2024(code_series: pd.Series) -> pd.Series:
    code = pd.to_numeric(code_series, errors="coerce")
    mapping = {
        1: "Sin nivel",
        2: "Inicial/Primaria",
        3: "Inicial/Primaria",
        4: "Inicial/Primaria",
        5: "Secundaria",
        6: "Secundaria",
        7: "Otro",
        8: "Superior no universitaria",
        9: "Superior no universitaria",
        10: "Superior universitaria",
        11: "Superior universitaria",
        12: "Posgrado",
    }
    return code.map(mapping)


def harmonize_education_2010(code_series: pd.Series) -> pd.Series:
    code = pd.to_numeric(code_series, errors="coerce")
    mapping = {
        1: "Sin nivel",
        2: "Inicial/Primaria",
        3: "Inicial/Primaria",
        4: "Secundaria",
        5: "Superior no universitaria",
        6: "Superior universitaria",
        7: "Posgrado",
    }
    return code.map(mapping)


def map_region_2024(code_series: pd.Series) -> pd.Series:
    return pd.to_numeric(code_series, errors="coerce").map(
        {
            1.0: "Resto Costa",
            2.0: "Sierra",
            3.0: "Selva",
            4.0: "Lima Metropolitana",
        }
    )


def map_region_2010(code_series: pd.Series) -> pd.Series:
    return pd.to_numeric(code_series, errors="coerce").map(
        {
            1.0: "Resto Costa",
            2.0: "Sierra",
            3.0: "Selva",
            4.0: "Lima Metropolitana",
        }
    )


def map_area(code_series: pd.Series) -> pd.Series:
    return pd.to_numeric(code_series, errors="coerce").map({1.0: "Urbano", 2.0: "Rural"})


def map_sex(code_series: pd.Series) -> pd.Series:
    return pd.to_numeric(code_series, errors="coerce").map({1.0: "Hombre", 2.0: "Mujer"})


def map_occupation_status_2024(code_series: pd.Series) -> pd.Series:
    mapping = {
        1.0: "Empleador o patrono",
        2.0: "Trabajador independiente",
        3.0: "Empleado u obrero",
        4.0: "Ayudante negocio familiar",
        5.0: "Ayudante empleo familiar",
        6.0: "Trabajador del hogar",
        7.0: "Practicante remunerado",
        8.0: "Practicante no remunerado",
        9.0: "Ayudante otro hogar",
        10.0: "Ayudante empleo otro hogar",
    }
    return pd.to_numeric(code_series, errors="coerce").map(mapping)


def map_occupation_status_2010(code_series: pd.Series) -> pd.Series:
    mapping = {
        1.0: "Empleador o patrono",
        2.0: "Trabajador independiente",
        3.0: "Empleado u obrero",
        4.0: "Empleado u obrero",
        5.0: "Ayudante negocio familiar",
        6.0: "Trabajador del hogar",
        7.0: "Otro",
    }
    return pd.to_numeric(code_series, errors="coerce").map(mapping)


def map_contract_2024(p715a: pd.Series, p715: pd.Series) -> pd.Series:
    p715a_num = pd.to_numeric(p715a, errors="coerce")
    p715_num = pd.to_numeric(p715, errors="coerce")
    out = pd.Series(pd.NA, index=p715.index, dtype="string")

    out.loc[p715_num.eq(1)] = "Permanente"
    out.loc[p715_num.eq(2)] = "Plazo fijo"
    out.loc[p715_num.eq(3)] = "Practicas"
    out.loc[p715_num.eq(4)] = "Locacion/SNP"
    out.loc[p715_num.eq(5)] = "CAS"
    out.loc[p715_num.eq(6)] = "Otro"
    out.loc[p715_num.eq(7)] = "Sin contrato"
    out.loc[p715a_num.eq(2) & out.isna()] = "Acuerdo verbal"
    out.loc[p715a_num.eq(3) & out.isna()] = "Sin contrato"
    return out


def map_firm_size_2024(p717: pd.Series, p717a: pd.Series) -> pd.Series:
    p717_num = pd.to_numeric(p717, errors="coerce")
    p717a_num = pd.to_numeric(p717a, errors="coerce")
    out = pd.Series(pd.NA, index=p717.index, dtype="string")
    out.loc[p717_num.eq(1)] = "1-20"
    out.loc[p717_num.eq(2)] = "21-50"
    out.loc[p717_num.eq(3)] = "51-100"
    out.loc[p717_num.eq(4)] = "101-500"
    out.loc[p717_num.eq(5)] = "500+"
    out.loc[p717a_num.eq(1) & out.isna()] = "1"
    return out


def normalize_sector_code(series: pd.Series) -> pd.Series:
    out = series.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
    out = out.str.extract(r"(\d+)")[0].astype("string")
    return out


def map_sector_group(code_series: pd.Series) -> pd.Series:
    code = code_series.astype("string")
    two_digit = pd.to_numeric(code.str.slice(0, 2), errors="coerce")
    out = pd.Series(pd.NA, index=code.index, dtype="string")
    out.loc[two_digit.between(1, 3, inclusive="both")] = "Agro y pesca"
    out.loc[two_digit.between(5, 9, inclusive="both")] = "Mineria"
    out.loc[two_digit.between(10, 33, inclusive="both")] = "Manufactura"
    out.loc[two_digit.between(35, 39, inclusive="both")] = "Electricidad/agua"
    out.loc[two_digit.between(41, 43, inclusive="both")] = "Construccion"
    out.loc[two_digit.between(45, 47, inclusive="both")] = "Comercio"
    out.loc[two_digit.between(49, 53, inclusive="both")] = "Transporte y almacenamiento"
    out.loc[two_digit.between(55, 56, inclusive="both")] = "Alojamiento y comidas"
    out.loc[two_digit.between(58, 63, inclusive="both")] = "Informacion y comunicaciones"
    out.loc[two_digit.between(64, 66, inclusive="both")] = "Finanzas y seguros"
    out.loc[two_digit.eq(68)] = "Actividades inmobiliarias"
    out.loc[two_digit.between(69, 82, inclusive="both")] = "Profesionales y administrativas"
    out.loc[two_digit.eq(84)] = "Administracion publica"
    out.loc[two_digit.eq(85)] = "Educacion"
    out.loc[two_digit.between(86, 88, inclusive="both")] = "Salud y asistencia social"
    out.loc[two_digit.between(90, 96, inclusive="both")] = "Otros servicios"
    out.loc[two_digit.between(97, 99, inclusive="both")] = "Hogares y organismos"
    return out


def assign_income_deciles(df: pd.DataFrame, income_col: str) -> pd.DataFrame:
    df = df.copy()
    df["income_decile"] = pd.NA
    for year in sorted(df["year"].dropna().unique()):
        mask = df["year"].eq(year)
        income = pd.to_numeric(df.loc[mask, income_col], errors="coerce")
        valid = income.notna() & income.gt(0)
        if valid.sum() < 10:
            continue
        ranked = income.loc[valid].rank(method="first")
        deciles = pd.qcut(ranked, 10, labels=[f"D{i}" for i in range(1, 11)])
        df.loc[deciles.index, "income_decile"] = deciles.astype("string")
    return df


def add_weight_helper_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    weights = pd.to_numeric(df["expanded_cases"], errors="coerce").fillna(0.0)
    weekday_hours = pd.to_numeric(df["commute_weekday_hours"], errors="coerce")
    weekend_hours = pd.to_numeric(df["commute_weekend_hours"], errors="coerce")

    weekday_positive = weekday_hours.gt(0)
    weekend_positive = weekend_hours.gt(0)

    df["weekday_weight_num"] = np.where(weekday_positive, weekday_hours * weights, 0.0)
    df["weekday_weight_den"] = np.where(weekday_positive, weights, 0.0)
    df["weekend_weight_num"] = np.where(weekend_positive, weekend_hours * weights, 0.0)
    df["weekend_weight_den"] = np.where(weekend_positive, weights, 0.0)
    return df


def build_2024_cube() -> pd.DataFrame:
    profile_path = find_single(RAW_2024_DIR, YEAR_2024_FILES["profile"])
    labor_path = find_single(RAW_2024_DIR, YEAR_2024_FILES["labor"])
    diary_path = find_single(RAW_2024_DIR, YEAR_2024_FILES["diary"])

    profile_cols = [
        "ID",
        "P201",
        "P204",
        "P205_A",
        "AREA",
        "REG_NAT",
        "UBIGEO",
        "NOMBREDD",
        "NOMBREPP",
        "NOMBREDI",
        "FACTORFINAL",
    ]
    profile = pd.read_stata(profile_path, convert_categoricals=False, columns=profile_cols)
    profile["ID"] = normalize_numeric_key(profile["ID"])
    profile["P201"] = normalize_numeric_key(profile["P201"])
    profile["sex"] = map_sex(profile["P204"])
    profile["age"] = pd.to_numeric(profile["P205_A"], errors="coerce")
    profile["age_group"] = build_age_group(profile["age"]).astype("string")
    profile["area_group"] = map_area(profile["AREA"])
    profile["region_group"] = map_region_2024(profile["REG_NAT"])
    profile["department"] = profile["NOMBREDD"].astype("string").str.strip()
    profile["province"] = profile["NOMBREPP"].astype("string").str.strip()
    profile["district"] = profile["NOMBREDI"].astype("string").str.strip()
    profile["ubigeo"] = profile["UBIGEO"].astype("string").str.strip()
    profile = profile[
        [
            "ID",
            "P201",
            "sex",
            "age",
            "age_group",
            "area_group",
            "region_group",
            "department",
            "province",
            "district",
            "ubigeo",
            "FACTORFINAL",
        ]
    ].drop_duplicates(subset=["ID", "P201"])

    labor_cols = [
        "ID",
        "P201",
        "P703",
        "P704",
        "P705",
        "P706_1",
        "P706_2",
        "P706_3",
        "P706_4",
        "P706_5",
        "P706_6",
        "P708_POD",
        "P709_POD",
        "P710",
        "P715A",
        "P715",
        "P717",
        "P717A",
        "P742",
        "P748",
        "P739_1",
        "P766",
    ]
    labor = pd.read_stata(labor_path, convert_categoricals=False, columns=labor_cols)
    labor["ID"] = normalize_numeric_key(labor["ID"])
    labor["P201"] = normalize_numeric_key(labor["P201"])

    worker_mask = pd.Series(False, index=labor.index)
    for col in ["P703", "P704", "P705", "P706_1", "P706_2", "P706_3", "P706_4", "P706_5", "P706_6"]:
        worker_mask = worker_mask | pd.to_numeric(labor[col], errors="coerce").eq(1)
    labor["is_worker"] = worker_mask

    labor["education_level"] = harmonize_education_2024(labor["P766"])
    labor["occupation_status"] = map_occupation_status_2024(labor["P710"])
    labor["occupation_status_code"] = normalize_numeric_key(labor["P710"])
    labor["economic_sector_code"] = normalize_sector_code(labor["P709_POD"])
    labor["economic_sector_group"] = map_sector_group(labor["economic_sector_code"])
    labor["firm_size"] = map_firm_size_2024(labor["P717"], labor["P717A"])
    labor["firm_size_code"] = normalize_numeric_key(labor["P717"])
    labor["contract_type"] = map_contract_2024(labor["P715A"], labor["P715"])
    labor["contract_type_code"] = normalize_numeric_key(labor["P715"])

    occ_status = pd.to_numeric(labor["P710"], errors="coerce")
    labor["labor_income_monthly"] = np.select(
        [
            occ_status.isin([1, 2]),
            occ_status.isin([3, 6, 7]),
        ],
        [
            pd.to_numeric(labor["P742"], errors="coerce").fillna(0)
            + pd.to_numeric(labor["P748"], errors="coerce").fillna(0),
            pd.to_numeric(labor["P739_1"], errors="coerce").fillna(0)
            + pd.to_numeric(labor["P748"], errors="coerce").fillna(0),
        ],
        default=np.nan,
    )
    labor.loc[labor["labor_income_monthly"].eq(0), "labor_income_monthly"] = np.nan

    labor = (
        labor.groupby(["ID", "P201"], as_index=False)
        .agg(
            {
                "is_worker": "max",
                "education_level": first_non_null,
                "occupation_status": first_non_null,
                "occupation_status_code": first_non_null,
                "economic_sector_code": first_non_null,
                "economic_sector_group": first_non_null,
                "firm_size": first_non_null,
                "firm_size_code": first_non_null,
                "contract_type": first_non_null,
                "contract_type_code": first_non_null,
                "labor_income_monthly": first_non_null,
            }
        )
    )

    diary = pd.read_stata(
        diary_path,
        convert_categoricals=False,
        columns=["ID", "P201", "P600_DSEM_ACT1", "P600_SAB_ACT1", "P600_DOM_ACT1"],
    )
    diary["ID"] = normalize_numeric_key(diary["ID"])
    diary["P201"] = normalize_numeric_key(diary["P201"])

    commute_codes = set(
        pd.read_excel(MASTER_PATH, sheet_name="cautal_codes", dtype={"code": "string"})
        .loc[lambda x: x["is_commute_work"].astype("string").str.lower().eq("true"), "code"]
        .astype("string")
        .str.strip()
    )
    for src, out in [("P600_DSEM_ACT1", "weekday_flag"), ("P600_SAB_ACT1", "saturday_flag"), ("P600_DOM_ACT1", "sunday_flag")]:
        diary[out] = normalize_numeric_key(diary[src]).isin(commute_codes).astype(int)

    commute = diary.groupby(["ID", "P201"], as_index=False)[["weekday_flag", "saturday_flag", "sunday_flag"]].sum()
    commute["commute_weekday_minutes"] = commute["weekday_flag"] * 10
    commute["commute_saturday_minutes"] = commute["saturday_flag"] * 10
    commute["commute_sunday_minutes"] = commute["sunday_flag"] * 10
    weekend_positive_days = (
        (commute["commute_saturday_minutes"] > 0).astype(int)
        + (commute["commute_sunday_minutes"] > 0).astype(int)
    )
    commute["commute_weekend_minutes"] = 0.0
    positive = weekend_positive_days > 0
    commute.loc[positive, "commute_weekend_minutes"] = (
        commute.loc[positive, "commute_saturday_minutes"]
        + commute.loc[positive, "commute_sunday_minutes"]
    ) / weekend_positive_days.loc[positive]
    commute["commute_weekday_hours"] = commute["commute_weekday_minutes"] / 60.0
    commute["commute_weekend_hours"] = commute["commute_weekend_minutes"] / 60.0
    commute["has_weekday_commute"] = commute["commute_weekday_minutes"] > 0
    commute["has_weekend_commute"] = commute["commute_weekend_minutes"] > 0

    df = profile.merge(labor, on=["ID", "P201"], how="left").merge(commute, on=["ID", "P201"], how="left")
    df["year"] = 2024
    df["expanded_cases"] = pd.to_numeric(df["FACTORFINAL"], errors="coerce")
    df["person_id"] = "2024_" + df["ID"].astype("string") + "_" + df["P201"].astype("string")
    df["source_year_note"] = "2024 ENUT"
    return df


def build_2010_cube() -> pd.DataFrame:
    profile_path = find_single(RAW_2010_DIR, YEAR_2010_FILES["profile"])
    labor_path = find_single(RAW_2010_DIR, YEAR_2010_FILES["labor"])

    profile_cols = ["CONGLOMERADO", "NSELV", "HOGAR", "P200_ID", "P204", "P205", "P209", "AREA", "region"]
    profile, _ = pyreadstat.read_sav(profile_path, usecols=profile_cols)
    profile["CONGLOMERADO"] = normalize_string_key(profile["CONGLOMERADO"]).str.zfill(5)
    profile["NSELV"] = normalize_string_key(profile["NSELV"]).str.zfill(3)
    profile["HOGAR"] = normalize_numeric_key(profile["HOGAR"])
    profile["person_no"] = normalize_numeric_key(profile["P200_ID"])
    profile["sex"] = map_sex(profile["P204"])
    profile["age"] = pd.to_numeric(profile["P205"], errors="coerce")
    profile["age_group"] = build_age_group(profile["age"]).astype("string")
    profile["area_group"] = map_area(profile["AREA"])
    profile["region_group"] = map_region_2010(profile["region"])
    profile["education_level"] = harmonize_education_2010(profile["P209"])
    profile["department"] = pd.NA
    profile["province"] = pd.NA
    profile["district"] = pd.NA
    profile["ubigeo"] = pd.NA
    profile = profile[
        [
            "CONGLOMERADO",
            "NSELV",
            "HOGAR",
            "person_no",
            "sex",
            "age",
            "age_group",
            "area_group",
            "region_group",
            "education_level",
            "department",
            "province",
            "district",
            "ubigeo",
        ]
    ].drop_duplicates()

    labor_cols = [
        "CONGLOMERADO",
        "NSELV",
        "HOGAR",
        "P600_A",
        "AREA",
        "region",
        "FAC500",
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
        "P606_A_COD",
        "P607_A_COD",
        "P608",
        "P615A",
        "P616A",
        "P617A",
        "P610_L_V_H",
        "P610_L_V_M",
        "P610_S_D_H",
        "P610_S_D_M",
        "P613_LV_H",
        "P613_LV_M",
        "P613_SD_H",
        "P613_SD_M",
    ]
    labor, _ = pyreadstat.read_sav(labor_path, usecols=labor_cols)
    labor["CONGLOMERADO"] = normalize_string_key(labor["CONGLOMERADO"]).str.zfill(5)
    labor["NSELV"] = normalize_string_key(labor["NSELV"]).str.zfill(3)
    labor["HOGAR"] = normalize_numeric_key(labor["HOGAR"])
    labor["person_no"] = normalize_numeric_key(labor["P600_A"])

    worker_mask = pd.Series(False, index=labor.index)
    for col in ["P603", "P604", "P605_1", "P605_2", "P605_3", "P605_4", "P605_5", "P605_6", "P605_7", "P605_8", "P605_9", "P605_10", "P605_11"]:
        worker_mask = worker_mask | pd.to_numeric(labor[col], errors="coerce").eq(1)
    labor["is_worker"] = worker_mask

    primary_weekday = (
        pd.to_numeric(labor["P610_L_V_H"], errors="coerce").fillna(0) * 60
        + pd.to_numeric(labor["P610_L_V_M"], errors="coerce").fillna(0)
    )
    primary_weekend = (
        pd.to_numeric(labor["P610_S_D_H"], errors="coerce").fillna(0) * 60
        + pd.to_numeric(labor["P610_S_D_M"], errors="coerce").fillna(0)
    )
    secondary_weekday = (
        pd.to_numeric(labor["P613_LV_H"], errors="coerce").fillna(0) * 60
        + pd.to_numeric(labor["P613_LV_M"], errors="coerce").fillna(0)
    )
    secondary_weekend = (
        pd.to_numeric(labor["P613_SD_H"], errors="coerce").fillna(0) * 60
        + pd.to_numeric(labor["P613_SD_M"], errors="coerce").fillna(0)
    )

    labor["commute_weekday_minutes"] = (primary_weekday + secondary_weekday) / 5.0
    labor["commute_weekend_minutes"] = (primary_weekend + secondary_weekend) / 2.0
    labor["commute_weekday_hours"] = labor["commute_weekday_minutes"] / 60.0
    labor["commute_weekend_hours"] = labor["commute_weekend_minutes"] / 60.0
    labor["has_weekday_commute"] = labor["commute_weekday_minutes"] > 0
    labor["has_weekend_commute"] = labor["commute_weekend_minutes"] > 0

    labor["occupation_status"] = map_occupation_status_2010(labor["P608"])
    labor["occupation_status_code"] = normalize_numeric_key(labor["P608"])
    labor["economic_sector_code"] = normalize_sector_code(labor["P607_A_COD"])
    labor["economic_sector_group"] = map_sector_group(labor["economic_sector_code"])
    labor["firm_size"] = pd.NA
    labor["firm_size_code"] = pd.NA
    labor["contract_type"] = pd.NA
    labor["contract_type_code"] = pd.NA
    labor["labor_income_monthly"] = (
        pd.to_numeric(labor["P615A"], errors="coerce").fillna(pd.to_numeric(labor["P616A"], errors="coerce"))
        + pd.to_numeric(labor["P617A"], errors="coerce").fillna(0)
    )
    labor.loc[labor["labor_income_monthly"].eq(0), "labor_income_monthly"] = np.nan

    df = labor.merge(profile, on=["CONGLOMERADO", "NSELV", "HOGAR", "person_no"], how="left")
    df["year"] = 2010
    df["expanded_cases"] = pd.to_numeric(df["FAC500"], errors="coerce")
    df["person_id"] = (
        "2010_"
        + df["CONGLOMERADO"].astype("string")
        + "_"
        + df["NSELV"].astype("string")
        + "_"
        + df["HOGAR"].astype("string")
        + "_"
        + df["person_no"].astype("string")
    )
    df["source_year_note"] = "2010 ENUT"
    return df


def build_inventory() -> pd.DataFrame:
    rows = [
        ("sex", 2010, "02_CAPITULO_200.sav", "P204", "Disponible", "Sexo de la persona"),
        ("sex", 2024, "V_ENUT2024_200.dta", "P204", "Disponible", "Sexo de la persona"),
        ("area_group", 2010, "02_CAPITULO_200.sav", "AREA", "Disponible", "Area urbano/rural"),
        ("area_group", 2024, "V_ENUT2024_200.dta", "AREA", "Disponible", "Area urbano/rural"),
        ("age", 2010, "02_CAPITULO_200.sav", "P205", "Disponible", "Edad en anos cumplidos"),
        ("age", 2024, "V_ENUT2024_200.dta", "P205_A", "Disponible", "Edad en anos cumplidos"),
        ("education_level", 2010, "02_CAPITULO_200.sav", "P209", "Disponible", "Nivel educativo armonizado"),
        ("education_level", 2024, "V_ENUT2024_700_800_900.dta", "P766", "Disponible", "Nivel educativo armonizado"),
        ("region_group", 2010, "02_CAPITULO_200.sav", "region", "Disponible", "Resto Costa/Sierra/Selva/Lima"),
        ("region_group", 2024, "V_ENUT2024_200.dta", "REG_NAT", "Disponible", "Resto Costa/Sierra/Selva/Lima"),
        ("department", 2010, "", "", "No disponible", "No identificado en modulos usados"),
        ("department", 2024, "V_ENUT2024_200.dta", "NOMBREDD", "Disponible", "Departamento"),
        ("province", 2010, "", "", "No disponible", "No identificado en modulos usados"),
        ("province", 2024, "V_ENUT2024_200.dta", "NOMBREPP", "Disponible", "Provincia"),
        ("district", 2010, "", "", "No disponible", "No identificado en modulos usados"),
        ("district", 2024, "V_ENUT2024_200.dta", "NOMBREDI", "Disponible", "Distrito"),
        ("ubigeo", 2010, "", "", "No disponible", "No identificado en modulos usados"),
        ("ubigeo", 2024, "V_ENUT2024_200.dta", "UBIGEO", "Disponible", "Ubigeo"),
        ("economic_sector", 2010, "06_CAPITULO_600.sav", "P607_A_COD", "Disponible", "Codigo CIIU proxificado a grupo"),
        ("economic_sector", 2024, "V_ENUT2024_700_800_900.dta", "P709_POD", "Disponible", "Codigo CIIU proxificado a grupo"),
        ("firm_size", 2010, "", "", "No disponible", "No variable comparable encontrada"),
        ("firm_size", 2024, "V_ENUT2024_700_800_900.dta", "P717/P717A", "Disponible", "Tamano de empresa"),
        ("contract_type", 2010, "", "", "No disponible", "No variable comparable encontrada"),
        ("contract_type", 2024, "V_ENUT2024_700_800_900.dta", "P715A/P715", "Disponible", "Tipo de contrato/acuerdo"),
        ("labor_income_monthly", 2010, "06_CAPITULO_600.sav", "P615A/P616A/P617A", "Proxy", "Ingreso laboral mensual aproximado"),
        ("labor_income_monthly", 2024, "V_ENUT2024_700_800_900.dta", "P742/P739_1/P748", "Proxy", "Ingreso laboral mensual aproximado"),
        ("income_decile", 2010, "Derivado", "labor_income_monthly", "Derivado", "Deciles no ponderados por anio"),
        ("income_decile", 2024, "Derivado", "labor_income_monthly", "Derivado", "Deciles no ponderados por anio"),
        ("commute_weekday_hours", 2010, "06_CAPITULO_600.sav", "P610/P613", "Disponible", "Promedio diario L-V"),
        ("commute_weekday_hours", 2024, "V_ENUT2024_600.dta", "P600_DSEM_ACT1 + CAUTAL 14", "Disponible", "Bloques de 10 min"),
        ("commute_weekend_hours", 2010, "06_CAPITULO_600.sav", "P610/P613", "Disponible", "Promedio diario S-D"),
        ("commute_weekend_hours", 2024, "V_ENUT2024_600.dta", "P600_SAB_ACT1/P600_DOM_ACT1 + CAUTAL 14", "Disponible", "Promedio sobre dias positivos"),
    ]
    return pd.DataFrame(rows, columns=["dimension", "year", "source_file", "source_variable", "availability", "notes"])


def build_harmonization_matrix() -> pd.DataFrame:
    rows = [
        ("sex", "P204", "P204", "Map 1=Hombre, 2=Mujer"),
        ("area_group", "AREA", "AREA", "Map 1=Urbano, 2=Rural"),
        ("age", "P205", "P205_A", "Edad en anos"),
        ("age_group", "Derivado de age", "Derivado de age", "12-17, 18-24, 25-34, 35-44, 45-54, 55-64, 65+"),
        ("region_group", "region", "REG_NAT", "Map a Resto Costa, Sierra, Selva, Lima Metropolitana"),
        ("education_level", "P209", "P766", "Colapsado a categorias armonizadas"),
        ("economic_sector_code", "P607_A_COD", "P709_POD", "Codigo sector economico"),
        ("economic_sector_group", "Derivado de P607_A_COD", "Derivado de P709_POD", "Agrupa por rangos CIIU"),
        ("firm_size", "NA", "P717/P717A", "No comparable en 2010"),
        ("contract_type", "NA", "P715A/P715", "No comparable en 2010"),
        ("labor_income_monthly", "P615A/P616A + P617A", "P742 o P739_1 + P748", "Proxy de ingreso laboral mensual"),
        ("income_decile", "Derivado", "Derivado", "Deciles no ponderados dentro de cada anio"),
        ("commute_weekday_minutes", "P610/P613 diario", "Diario 600 + CAUTAL 14", "Tiempo promedio diario"),
        ("commute_weekend_minutes", "P610/P613 diario", "Promedio sobre sabado/domingo con desplazamiento positivo", "Tiempo promedio diario"),
        (
            "weekday_weight_num",
            "Derivado de commute_weekday_hours * expanded_cases",
            "Derivado de commute_weekday_hours * expanded_cases",
            "Numerador ponderado para Cuadro 1, solo commute_weekday_hours > 0",
        ),
        (
            "weekday_weight_den",
            "Derivado de expanded_cases",
            "Derivado de expanded_cases",
            "Denominador ponderado para Cuadro 1, solo commute_weekday_hours > 0",
        ),
        (
            "weekend_weight_num",
            "Derivado de commute_weekend_hours * expanded_cases",
            "Derivado de commute_weekend_hours * expanded_cases",
            "Numerador ponderado para Cuadro 1, solo commute_weekend_hours > 0",
        ),
        (
            "weekend_weight_den",
            "Derivado de expanded_cases",
            "Derivado de expanded_cases",
            "Denominador ponderado para Cuadro 1, solo commute_weekend_hours > 0",
        ),
    ]
    return pd.DataFrame(rows, columns=["harmonized_column", "source_2010", "source_2024", "harmonization_rule"])


def build_data_dictionary() -> pd.DataFrame:
    rows = [
        ("person_id", "Identificador armonizado de persona por anio"),
        ("year", "Anio de la ENUT"),
        ("expanded_cases", "Factor de expansion para agregaciones ponderadas"),
        ("is_worker", "Indicador de ocupado"),
        ("sex", "Sexo armonizado"),
        ("age", "Edad en anos"),
        ("age_group", "Rango de edad"),
        ("area_group", "Urbano o Rural"),
        ("region_group", "Resto Costa, Sierra, Selva o Lima Metropolitana"),
        ("department", "Departamento, disponible en 2024"),
        ("province", "Provincia, disponible en 2024"),
        ("district", "Distrito, disponible en 2024"),
        ("ubigeo", "Ubigeo, disponible en 2024"),
        ("education_level", "Nivel educativo armonizado"),
        ("occupation_status", "Categoria ocupacional armonizada"),
        ("occupation_status_code", "Codigo raw de categoria ocupacional"),
        ("economic_sector_code", "Codigo raw del sector economico"),
        ("economic_sector_group", "Grupo amplio del sector economico"),
        ("firm_size", "Tamano de empresa armonizado"),
        ("firm_size_code", "Codigo raw de tamano de empresa"),
        ("contract_type", "Tipo de contrato/acuerdo armonizado"),
        ("contract_type_code", "Codigo raw de contrato"),
        ("labor_income_monthly", "Proxy de ingreso laboral mensual"),
        ("income_decile", "Decil de ingreso dentro de anio"),
        ("commute_weekday_minutes", "Minutos promedio diarios de traslado al trabajo L-V"),
        ("commute_weekday_hours", "Horas promedio diarias de traslado al trabajo L-V"),
        ("commute_weekend_minutes", "Minutos promedio diarios de traslado al trabajo fin de semana"),
        ("commute_weekend_hours", "Horas promedio diarias de traslado al trabajo fin de semana"),
        ("weekday_weight_num", "Numerador ponderado para Cuadro 1: commute_weekday_hours * expanded_cases si weekday > 0"),
        ("weekday_weight_den", "Denominador ponderado para Cuadro 1: expanded_cases si weekday > 0"),
        ("weekend_weight_num", "Numerador ponderado para Cuadro 1: commute_weekend_hours * expanded_cases si weekend > 0"),
        ("weekend_weight_den", "Denominador ponderado para Cuadro 1: expanded_cases si weekend > 0"),
        ("has_weekday_commute", "Indicador de desplazamiento positivo en dias de semana"),
        ("has_weekend_commute", "Indicador de desplazamiento positivo en fin de semana"),
        ("source_year_note", "Nota sobre la fuente/origen del anio"),
    ]
    return pd.DataFrame(rows, columns=["column_name", "description"])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    cube_2010 = build_2010_cube()
    cube_2024 = build_2024_cube()
    cube = pd.concat([cube_2010, cube_2024], ignore_index=True, sort=False)
    cube = cube[cube["is_worker"] == True].copy()
    cube = assign_income_deciles(cube, "labor_income_monthly")
    cube = add_weight_helper_columns(cube)

    column_order = [
        "person_id",
        "year",
        "expanded_cases",
        "is_worker",
        "sex",
        "age",
        "age_group",
        "area_group",
        "region_group",
        "department",
        "province",
        "district",
        "ubigeo",
        "education_level",
        "occupation_status",
        "occupation_status_code",
        "economic_sector_code",
        "economic_sector_group",
        "firm_size",
        "firm_size_code",
        "contract_type",
        "contract_type_code",
        "labor_income_monthly",
        "income_decile",
        "commute_weekday_minutes",
        "commute_weekday_hours",
        "commute_weekend_minutes",
        "commute_weekend_hours",
        "weekday_weight_num",
        "weekday_weight_den",
        "weekend_weight_num",
        "weekend_weight_den",
        "has_weekday_commute",
        "has_weekend_commute",
        "source_year_note",
    ]
    for col in column_order:
        if col not in cube.columns:
            cube[col] = pd.NA
    cube = cube[column_order]

    inventory = build_inventory()
    matrix = build_harmonization_matrix()
    dictionary = build_data_dictionary()

    for path, df in [
        (OUT_CSV, cube),
        (OUT_INVENTORY, inventory),
        (OUT_MATRIX, matrix),
        (OUT_DICT, dictionary),
    ]:
        ensure_parent(path)
        df.to_csv(path, index=False, encoding="utf-8")
        LOGGER.info("Archivo guardado en: %s", path)

    try:
        ensure_parent(OUT_PARQUET)
        cube.to_parquet(OUT_PARQUET, index=False)
        LOGGER.info("Archivo guardado en: %s", OUT_PARQUET)
    except Exception as exc:
        LOGGER.warning("No se pudo guardar parquet: %s", exc)

    print(f"Filas commute_cube_person: {len(cube)}")
    print(cube[["year", "sex", "area_group", "age_group", "income_decile", "commute_weekday_hours", "commute_weekend_hours"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
