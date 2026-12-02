"""Leitura do CSV exportado pelo Mercury (Stationary Analysis > Experiment > Export results)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

# Nome da métrica no Mercury -> coluna
METRICAS = {"U_busy": "U", "P_idle": "P_idle", "E_queue": "Q", "Ploss": "Ploss"}


def ler_experimento(caminho: str | Path) -> pd.DataFrame:
    """Uma linha por valor de arrivalMean, com lam = 1/arrivalMean e as quatro métricas.

    O GTH devolve valores da ordem de -1e-9 para probabilidades quase nulas.
    Esses valores viram zero."""
    bruto = pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    tab = (bruto.pivot_table(index="Parameter Value", columns="Metric", values="Value")
                .rename(columns=METRICAS)
                .rename_axis(index="arrivalMean", columns=None)
                .reset_index())
    tab["arrivalMean"] = tab["arrivalMean"].round(6)
    tab["Ploss"] = tab["Ploss"].clip(lower=0.0)
    tab.insert(1, "lam", 1.0 / tab["arrivalMean"])
    return tab.sort_values("lam").reset_index(drop=True)
