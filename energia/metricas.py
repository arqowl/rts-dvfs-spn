"""Métricas de desempenho, energia e custo a partir de U, Q e Ploss.

    X      = U * mu                       vazão (= lam * (1 - Ploss))
    MRT    = Q / X                        Lei de Little (Little, 1961)
    E[P]   = U * P_ativo + (1-U) * P_sleep
    E_task = E[P] / X                     J por tarefa concluída
    EDP    = E_task * MRT                 (Gonzalez e Horowitz, 1996)
    C_task = E_task * T / 3,6e6           R$ por tarefa (T em R$/kWh)
    C_ano  = E[P] * 8760 * T / 1000       R$ por ano de operação contínua
    H_ano  = Q * 8760                     tarefa-horas de espera por ano (Little: Q = X * MRT)
"""
from __future__ import annotations

import pandas as pd

from .parametros import Cenario

J_POR_KWH = 3.6e6
HORAS_ANO = 8760


def derivar(tab: pd.DataFrame, cen: Cenario, tarifa: float) -> pd.DataFrame:
    """`tab` precisa das colunas lam, U, Q e Ploss (uma linha por carga)."""
    t = tab.copy()
    t["X"] = t["U"] * cen.mu
    t["MRT"] = t["Q"] / t["X"]
    t["EP"] = t["U"] * cen.p_ativo + (1 - t["U"]) * cen.p_sleep
    t["Etask"] = t["EP"] / t["X"]
    t["EDP"] = t["Etask"] * t["MRT"]
    t["custo_1M"] = t["Etask"] * 1e6 / J_POR_KWH * tarifa
    t["custo_ano"] = t["EP"] * HORAS_ANO / 1000 * tarifa
    t["horas_ano"] = t["Q"] * HORAS_ANO
    t.insert(0, "cenario", cen.nome)
    return t


def equilibrio(tab: pd.DataFrame, a: str = "DVFS", b: str = "RTS") -> pd.DataFrame:
    """Por carga: R$ economizados por ano, tarefa-horas de espera a mais por ano e o
    valor da hora de espera que empata as duas estratégias (R$ por tarefa-hora)."""
    A = tab[tab.cenario == a].set_index("lam")
    B = tab[tab.cenario == b].set_index("lam")
    r = pd.DataFrame({"economia_R$_ano": B["custo_ano"] - A["custo_ano"],
                      "espera_extra_h_ano": A["horas_ano"] - B["horas_ano"],
                      "Ploss_" + a: A["Ploss"]})
    r["R$_por_hora_de_espera"] = r["economia_R$_ano"] / r["espera_extra_h_ano"]
    return r.reset_index()
