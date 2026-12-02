"""Simulação de eventos discretos da fila M/M/1/K com contabilidade de energia.

Serve para validar o modelo analítico e para comparar as estratégias com teste de
hipótese. As duas estratégias recebem os mesmos números aleatórios em cada replicação
(números aleatórios comuns, Law, 2015): os mesmos instantes de chegada e o mesmo
trabalho W ~ Exp(1) por tarefa. O tempo de serviço é W / mu. Assim a diferença entre
as estratégias vem só da velocidade e da potência da CPU.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .parametros import Cenario


@dataclass(frozen=True)
class Plano:
    n_replicacoes: int = 30
    n_chegadas: int = 20_000    # chegadas por replicação
    aquecimento: int = 2_000    # chegadas descartadas no início (fase transitória)
    semente: int = 20261201


def _rodar(chegadas: np.ndarray, trabalho: np.ndarray, cen: Cenario, K: int,
           aquecimento: int) -> dict[str, float]:
    servico = trabalho / cen.mu
    saida = np.full(len(chegadas), np.nan)
    no_sistema: deque[float] = deque()          # saídas das tarefas ainda no sistema (FCFS)
    ultima = 0.0
    for i, a in enumerate(chegadas):
        while no_sistema and no_sistema[0] <= a:
            no_sistema.popleft()
        if len(no_sistema) < K:                  # enter; senão, loss
            ultima = max(a, ultima) + servico[i]
            saida[i] = ultima
            no_sistema.append(ultima)
    t0, t1 = chegadas[aquecimento], chegadas[-1]
    T = t1 - t0
    janela = slice(aquecimento, None)
    admitida = ~np.isnan(saida)
    s, d = servico[admitida], saida[admitida]
    ocupado = np.clip(np.minimum(d, t1) - np.maximum(d - s, t0), 0.0, None).sum()
    concluidas = int(((d >= t0) & (d <= t1)).sum())
    U = ocupado / T
    energia = ocupado * cen.p_ativo + (T - ocupado) * cen.p_sleep
    resp = (saida - chegadas)[janela]
    mrt = float(np.nanmean(resp))
    etask = energia / concluidas
    return {"U": U, "MRT": mrt, "X": concluidas / T,
            "Ploss": float(np.isnan(saida[janela]).mean()),
            "EP": energia / T, "Etask": etask, "EDP": etask * mrt}


def replicacoes(lams: list[float], cenarios: dict[str, Cenario], K: int,
                plano: Plano = Plano()) -> pd.DataFrame:
    """Uma linha por (replicação, carga, cenário)."""
    linhas = []
    raiz = np.random.SeedSequence(plano.semente)
    filhas = raiz.spawn(len(lams) * plano.n_replicacoes)
    for i, lam in enumerate(lams):
        for r in range(plano.n_replicacoes):
            rng = np.random.default_rng(filhas[i * plano.n_replicacoes + r])
            chegadas = np.cumsum(rng.exponential(1 / lam, plano.n_chegadas))
            trabalho = rng.exponential(1.0, plano.n_chegadas)
            for cen in cenarios.values():
                m = _rodar(chegadas, trabalho, cen, K, plano.aquecimento)
                linhas.append({"cenario": cen.nome, "lam": lam, "rep": r, **m})
    return pd.DataFrame(linhas)
