"""Sensibilidade ao nível de frequência do DVFS.

A potência ativa segue P(f) = P_static + P_dyn * f^3, com f = frequência relativa ao
clock máximo. Vem de P = C*f*V^2 + P_static (Le Sueur e Heiser, 2010) supondo a tensão
proporcional à frequência. P_static e P_dyn são calibrados pelos dois cenários do
estudo: P(1) = P_ativo do Race-to-Sleep e P(f_dvfs) = P_ativo do DVFS.
A taxa de serviço é mu(f) = mu_max * f. As métricas saem da CTMC exata (sem simulação).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import fila


def calibrar(p_max: float, f_dvfs: float, p_dvfs: float) -> tuple[float, float]:
    """(P_static, P_dyn) tais que P(1) = p_max e P(f_dvfs) = p_dvfs."""
    p_dyn = (p_max - p_dvfs) / (1 - f_dvfs ** 3)
    return p_max - p_dyn, p_dyn


def avaliar(lam: float, f: float, mu_max: float, K: int, p_static: float, p_dyn: float,
            p_sleep: float) -> dict[str, float]:
    mu = mu_max * f
    m = fila.medidas(fila.gth(fila.gerador(lam, mu, K)))
    X = m["U"] * mu
    mrt = m["Q"] / X
    ep = m["U"] * (p_static + p_dyn * f ** 3) + (1 - m["U"]) * p_sleep
    etask = ep / X
    return {"lam": lam, "f": f, "mu": mu, "U": m["U"], "Ploss": m["Ploss"], "MRT": mrt,
            "Etask": etask, "EDP": etask * mrt}


def melhor_nivel(lams, sla: float | None, mu_max: float, K: int, p_static: float,
                 p_dyn: float, p_sleep: float, criterio: str = "Etask",
                 fs=np.round(np.arange(0.30, 1.0001, 0.01), 2)) -> pd.DataFrame:
    """Para cada carga, o f que minimiza `criterio` com MRT <= sla (sla em s; None = sem limite).
    Só entram níveis com utilização abaixo de 0,95. Compara com f = 1 (Race-to-Sleep)."""
    linhas = []
    for lam in lams:
        base = avaliar(lam, 1.0, mu_max, K, p_static, p_dyn, p_sleep)
        cand = [avaliar(lam, f, mu_max, K, p_static, p_dyn, p_sleep) for f in fs
                if lam < 0.95 * mu_max * f]
        cand = [c for c in cand if sla is None or c["MRT"] <= sla]
        b = min(cand, key=lambda c: c[criterio])
        linhas.append({**b, "Etask_rts": base["Etask"], "MRT_rts": base["MRT"], "EDP_rts": base["EDP"],
                       "economia_%": 100 * (1 - b["Etask"] / base["Etask"]),
                       "EDP_rel": b["EDP"] / base["EDP"]})
    return pd.DataFrame(linhas)
