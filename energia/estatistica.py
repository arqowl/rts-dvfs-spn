"""Intervalos de confiança e o teste de hipótese do estudo.

- Conferência da simulação: IC de 95% (t de Student) da média de n replicações
  independentes; o valor do Mercury deve cair dentro do IC (Law, 2015; Pinheiro et al., 2023).
- Teste de hipótese: é melhor ser lebre (Race-to-Sleep) ou tartaruga (DVFS)? Critério EDP.
  H0: EDP(DVFS) <= EDP(RTS), a tartaruga é pelo menos tão eficiente quanto a lebre.
  H1: EDP(RTS) < EDP(DVFS), a lebre é mais eficiente.
  Teste t pareado unilateral por carga, com números aleatórios comuns (Law, 2015), e
  correção de Holm (1979) para as várias cargas.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

CONF = 0.95


def ic(x: np.ndarray, conf: float = CONF) -> tuple[float, float]:
    """Média e meia-largura do IC t."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    return float(x.mean()), float(stats.t.ppf((1 + conf) / 2, n - 1) * x.std(ddof=1) / np.sqrt(n))


def holm(p: pd.Series) -> pd.Series:
    """p-valores ajustados por Holm (1979)."""
    ordem = p.sort_values()
    m = len(p)
    aj = np.maximum.accumulate([(m - i) * v for i, v in enumerate(ordem.to_numpy())])
    return pd.Series(np.minimum(aj, 1.0), index=ordem.index).reindex(p.index)


def validar(sim: pd.DataFrame, ref: pd.DataFrame, metricas=("U", "MRT")) -> pd.DataFrame:
    """Confere a simulação com o valor exato (`ref`: cenario, lam, métricas): o valor do
    Mercury deve cair no IC de 95% da média das replicações."""
    linhas = []
    for (cen, lam), g in sim.groupby(["cenario", "lam"]):
        r = ref[(ref["cenario"] == cen) & np.isclose(ref["lam"], lam)].iloc[0]
        for m in metricas:
            media, h = ic(g[m])
            linhas.append({"cenario": cen, "lam": lam, "metrica": m, "mercury": r[m],
                           "media_sim": media, "ic_inf": media - h, "ic_sup": media + h,
                           "contem": media - h <= r[m] <= media + h})
    return pd.DataFrame(linhas)


def diferencas(sim: pd.DataFrame, metricas=("Etask", "MRT", "EDP"),
               a: str = "DVFS", b: str = "RTS") -> pd.DataFrame:
    """Descritivo: diferença pareada a - b por carga, com IC de 95%."""
    larga = sim.pivot_table(index=["lam", "rep"], columns="cenario", values=list(metricas))
    linhas = []
    for lam, g in larga.groupby(level="lam"):
        for m in metricas:
            d = (g[(m, a)] - g[(m, b)]).to_numpy()
            media, h = ic(d)
            base = g[(m, b)].mean()
            linhas.append({"lam": lam, "metrica": m, "media_b": base, "media_a": g[(m, a)].mean(),
                           "dif": media, "ic_inf": media - h, "ic_sup": media + h,
                           "dif_rel_%": 100 * media / base})
    return pd.DataFrame(linhas)


def teste_lebre_tartaruga(sim: pd.DataFrame) -> pd.DataFrame:
    """H0: EDP(DVFS) <= EDP(RTS).  H1: EDP(RTS) < EDP(DVFS).  t pareado unilateral por carga."""
    larga = sim.pivot_table(index=["lam", "rep"], columns="cenario", values="EDP")
    linhas = []
    for lam, g in larga.groupby(level="lam"):
        d = (g["DVFS"] - g["RTS"]).to_numpy()
        media, h = ic(d)
        t = stats.ttest_rel(g["DVFS"], g["RTS"], alternative="greater")
        linhas.append({"lam": lam, "EDP_lebre": g["RTS"].mean(), "EDP_tartaruga": g["DVFS"].mean(),
                       "dif": media, "ic_inf": media - h, "ic_sup": media + h,
                       "t": t.statistic, "p": t.pvalue})
    res = pd.DataFrame(linhas)
    res["p_holm"] = holm(res["p"])
    res["rejeita_H0"] = res["p_holm"] < 0.05
    return res
