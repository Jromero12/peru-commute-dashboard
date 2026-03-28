from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.table1_common import ensure_parent


LOGGER = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PATH_2010 = PROJECT_ROOT / "data" / "processed" / "table1_2010_long.csv"
PATH_2024 = PROJECT_ROOT / "data" / "processed" / "table1_2024_long.csv"
OUT_MASTER = PROJECT_ROOT / "data" / "processed" / "table1_master.csv"
OUT_FINAL = PROJECT_ROOT / "outputs" / "tables" / "table1_replicated.csv"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    for path in [PATH_2010, PATH_2024]:
        if not path.exists():
            raise FileNotFoundError(f"No se encontro input requerido: {path}")

    df_2010 = pd.read_csv(PATH_2010)
    df_2024 = pd.read_csv(PATH_2024)
    master = pd.concat([df_2010, df_2024], ignore_index=True)

    pivot = (
        master.pivot_table(
            index=["category_type", "category", "day_group"],
            columns="year",
            values="mean_hours",
            aggfunc="first",
        )
        .reset_index()
        .rename_axis(columns=None)
    )
    pivot["var_pct"] = np.where(
        pivot[2010].notna() & pivot[2024].notna() & (pivot[2010] != 0),
        ((pivot[2024] / pivot[2010]) - 1.0) * 100.0,
        np.nan,
    )

    master = master.merge(
        pivot[["category_type", "category", "day_group", "var_pct"]],
        on=["category_type", "category", "day_group"],
        how="left",
    )

    ensure_parent(OUT_MASTER)
    master.to_csv(OUT_MASTER, index=False, encoding="utf-8")

    final = (
        pivot.pivot(index="category", columns="day_group", values=[2010, 2024, "var_pct"])
        .reset_index()
    )
    final.columns = [
        "category",
        "weekday_2010",
        "weekend_2010",
        "weekday_2024",
        "weekend_2024",
        "weekday_var_pct",
        "weekend_var_pct",
    ]

    ordered_categories = ["Total", "Hombre", "Mujer", "Urbano", "Rural"]
    final["sort_key"] = final["category"].map({v: i for i, v in enumerate(ordered_categories)})
    final = final.sort_values("sort_key").drop(columns="sort_key")
    final = final[
        [
            "category",
            "weekday_2010",
            "weekday_2024",
            "weekday_var_pct",
            "weekend_2010",
            "weekend_2024",
            "weekend_var_pct",
        ]
    ]

    ensure_parent(OUT_FINAL)
    final.to_csv(OUT_FINAL, index=False, encoding="utf-8")

    print(f"Filas table1_master: {len(master)}")
    print(final.to_string(index=False))
    LOGGER.info("Master guardado en: %s", OUT_MASTER)
    LOGGER.info("Tabla final replicada guardada en: %s", OUT_FINAL)


if __name__ == "__main__":
    main()
