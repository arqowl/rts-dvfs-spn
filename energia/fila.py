"""CTMC da fila M/M/1/K, que é a cadeia gerada pela SPN do Mercury.

O estado é o número de marcas em buffer (0 a K). A SPN tem K + 1 estados tangíveis:
generated só recebe marcas por um instante, porque enter e loss são imediatas.
"""
from __future__ import annotations

import numpy as np


def gerador(lam: float, mu: float, K: int) -> np.ndarray:
    """Gerador infinitesimal Q da cadeia de nascimento e morte (chegada lam, serviço mu)."""
    Q = np.zeros((K + 1, K + 1))
    for n in range(K):
        Q[n, n + 1] = lam          # generate + enter
        Q[n + 1, n] = mu           # service (servidor único)
    np.fill_diagonal(Q, -Q.sum(axis=1))
    return Q


def gth(Q: np.ndarray) -> np.ndarray:
    """Distribuição estacionária pelo algoritmo GTH (Grassmann, Taksar e Heyman, 1985),
    o método 'Direct - GTH' da análise estacionária do Mercury. Não usa subtrações,
    por isso é numericamente estável."""
    A = np.array(Q, dtype=float)
    np.fill_diagonal(A, 0.0)
    n = len(A)
    for k in range(n - 1, 0, -1):
        s = A[k, :k].sum()
        A[:k, k] /= s
        A[:k, :k] += np.outer(A[:k, k], A[k, :k])
    pi = np.zeros(n)
    pi[0] = 1.0
    for j in range(1, n):
        pi[j] = pi[:j] @ A[:j, j]
    return pi / pi.sum()


def fechada(lam: float, mu: float, K: int) -> np.ndarray:
    """Solução fechada da M/M/1/K: pi_n proporcional a rho^n (Kleinrock, 1975)."""
    rho = lam / mu
    pi = rho ** np.arange(K + 1)
    return pi / pi.sum()


def medidas(pi: np.ndarray) -> dict[str, float]:
    """As mesmas métricas definidas no Mercury."""
    n = np.arange(len(pi))
    return {"U": 1 - pi[0],            # P{#buffer>0}
            "Q": float(n @ pi),        # E{#buffer}
            "Ploss": pi[-1]}           # P{#free=0}
