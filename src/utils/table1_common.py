from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    valid = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not valid.any():
        return float("nan")
    return float(np.average(values[valid], weights=weights[valid]))


def weighted_sum(weights: np.ndarray) -> float:
    valid = np.isfinite(weights) & (weights > 0)
    if not valid.any():
        return 0.0
    return float(weights[valid].sum())


def normalize_numeric_key(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    out = pd.Series(pd.NA, index=series.index, dtype="string")
    mask = numeric.notna()
    if mask.any():
        out.loc[mask] = numeric.loc[mask].round(0).astype("Int64").astype("string")
    return out


def normalize_string_key(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)


def summarize_long(
    df: pd.DataFrame,
    year: int,
    value_map: dict[str, str],
    weight_col: str,
    sex_col: str = "sex",
    area_col: str = "area_group",
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    group_specs = [
        ("overall", "Total", pd.Series(True, index=df.index)),
        ("sex", "Hombre", df[sex_col].eq("Hombre")),
        ("sex", "Mujer", df[sex_col].eq("Mujer")),
        ("area", "Urbano", df[area_col].eq("Urbano")),
        ("area", "Rural", df[area_col].eq("Rural")),
    ]

    for day_group, value_col in value_map.items():
        for category_type, category, mask in group_specs:
            subset = df.loc[mask].copy()
            values = pd.to_numeric(subset[value_col], errors="coerce").to_numpy(dtype=float)
            weights = pd.to_numeric(subset[weight_col], errors="coerce").to_numpy(dtype=float)
            valid = np.isfinite(values) & np.isfinite(weights) & (weights > 0)

            rows.append(
                {
                    "year": year,
                    "day_group": day_group,
                    "category_type": category_type,
                    "category": category,
                    "mean_minutes": weighted_mean(values, weights),
                    "mean_hours": weighted_mean(values, weights) / 60.0 if valid.any() else float("nan"),
                    "weighted_n": weighted_sum(weights[valid]),
                    "raw_n": int(valid.sum()),
                }
            )

    return pd.DataFrame(rows)


def preview_from_long(df: pd.DataFrame) -> pd.DataFrame:
    preview = (
        df.pivot(index="category", columns="day_group", values="mean_hours")
        .reset_index()
        .rename_axis(columns=None)
    )
    ordered_categories = ["Total", "Hombre", "Mujer", "Urbano", "Rural"]
    preview["sort_key"] = preview["category"].map({v: i for i, v in enumerate(ordered_categories)})
    preview = preview.sort_values("sort_key").drop(columns="sort_key")
    return preview


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
