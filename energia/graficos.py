"""Figuras do notebook (gravadas em notebooks/resultados/)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

COR = {"RTS": "#b03a2e", "DVFS": "#1f6f8b"}
ROTULO = {"RTS": "Race-to-Sleep", "DVFS": "DVFS"}


def _salvar(fig, caminho: Path | None):
    fig.tight_layout()
    if caminho is not None:
        fig.savefig(caminho, dpi=200)
    return fig


def metricas(tab: pd.DataFrame, caminho: Path | None = None):
    itens = [("Etask", 1, "Energia por tarefa (J)"), ("MRT", 1e3, "Tempo médio de resposta (ms)"),
             ("EDP", 1e3, "EDP (mJ·s)"), ("EP", 1, "Potência média E[P] (W)")]
    fig, axs = plt.subplots(2, 2, figsize=(10, 7))
    for ax, (m, f, titulo) in zip(axs.flat, itens):
        for c, g in tab.groupby("cenario"):
            ax.plot(g["lam"], g[m] * f, "o-", ms=3.5, color=COR[c], label=ROTULO[c])
        ax.set(title=titulo, xlabel="λ (tarefas/s)")
        ax.grid(alpha=0.3)
    axs[0, 0].legend()
    return _salvar(fig, caminho)


def validacao(val: pd.DataFrame, caminho: Path | None = None):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (m, f, titulo) in zip(axs, [("U", 1, "Utilização U"), ("MRT", 1e3, "MRT (ms)")]):
        for c, g in val[val["metrica"] == m].groupby("cenario"):
            ax.plot(g["lam"], g["mercury"] * f, "-", color=COR[c], label=f"{ROTULO[c]}: Mercury")
            ax.errorbar(g["lam"], g["media_sim"] * f,
                        yerr=(g["ic_sup"] - g["media_sim"]) * f, fmt="o", ms=4, capsize=3,
                        color=COR[c], label=f"{ROTULO[c]}: simulação (IC 95%)")
        ax.set(title=titulo, xlabel="λ (tarefas/s)")
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=8)
    return _salvar(fig, caminho)


def tradeoff(tab: pd.DataFrame, caminho: Path | None = None):
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for c, g in tab.groupby("cenario"):
        ax.plot(g["MRT"] * 1e3, g["Etask"], "o-", ms=3.5, color=COR[c], label=ROTULO[c])
    ax.set(xlabel="MRT (ms)", ylabel="Energia por tarefa (J)",
           title="Cada ponto é uma carga λ")
    ax.grid(alpha=0.3)
    ax.legend()
    return _salvar(fig, caminho)
