"""Parâmetros do estudo, lidos de parametros.json na raiz do repositório."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Cenario:
    nome: str            # chave curta: "RTS" ou "DVFS"
    rotulo: str          # nome nos gráficos
    arquivo: str         # CSV exportado do Mercury, em dados/
    service_mean: float  # Definition serviceMean do Mercury = 1/mu (s)
    p_ativo: float       # potência com a CPU ocupada (W)
    p_sleep: float       # potência com a fila vazia (W)

    @property
    def mu(self) -> float:
        return 1.0 / self.service_mean


@dataclass(frozen=True)
class Parametros:
    K: int                       # capacidade do sistema (marcas iniciais de free)
    tarifa: float                # R$/kWh
    cenarios: dict[str, Cenario]

    @classmethod
    def ler(cls, caminho: str | Path) -> "Parametros":
        d = json.loads(Path(caminho).read_text(encoding="utf-8"))
        cen = {k: Cenario(k, v["rotulo"], v["arquivo"], v["serviceMean"], v["P_ativo"], v["P_sleep"])
               for k, v in d["cenarios"].items()}
        return cls(d["K"], d["tarifa_R$_kWh"], cen)
