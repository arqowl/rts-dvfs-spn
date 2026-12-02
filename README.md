# Race-to-Sleep × DVFS com Redes de Petri Estocásticas

Este repositório compara duas estratégias de gerenciamento de energia de um processador:

- **Race-to-Sleep:** roda no clock máximo e dorme quando a fila esvazia.
- **DVFS:** roda com tensão e frequência menores.

O sistema é uma fila M/M/1/K modelada como SPN e resolvida no Mercury 7 (SILVA et al., 2015; PINHEIRO et al., 2021). O notebook faz quatro coisas:

- confere o modelo;
- calcula energia, EDP e custo;
- valida o modelo por simulação de eventos discretos;
- testa a hipótese do estudo: pelo EDP, é melhor ser lebre (Race-to-Sleep) ou tartaruga (DVFS)?

Trabalho da disciplina de Modelagem e Simulação de Sistemas Computacionais.

## Modelo

| Elemento | Tipo (GSPN) | Papel |
|---|---|---|
| `free` | lugar, K = 10 marcas | vagas livres no sistema |
| `generated` | lugar | tarefa que acabou de chegar |
| `buffer` | lugar | tarefas no sistema (fila + serviço) |
| `generate` | transição temporizada, exponencial | chegadas, delay = arrivalMean = 1/λ |
| `enter` | transição imediata | entra se houver vaga |
| `loss` | transição imediata com arco inibidor de `free` | descarta a tarefa se `free` = 0 |
| `service` | transição temporizada, exponencial, servidor único | atendimento, delay = serviceMean = 1/μ |

Os tipos seguem o formalismo GSPN (AJMONE MARSAN et al., 1995; MACIEL, 2023):

- **Transição temporizada:** dispara após um atraso exponencial.
- **Transição imediata:** dispara em tempo zero e tem prioridade sobre as temporizadas.
- **Arco inibidor:** impede o disparo enquanto o lugar de origem tiver marcas.
- **Servidor único** (SSS no Mercury): atende uma tarefa por vez, que é o "1" da M/M/1/K.

A SPN gera uma CTMC com K + 1 = 11 estados (AJMONE MARSAN et al., 1995). O Mercury a resolve pelo método Direct - GTH (GRASSMANN; TAKSAR; HEYMAN, 1985).

Métricas definidas no Mercury: `U_busy` = P{#buffer>0}, `P_idle` = P{#buffer=0}, `E_queue` = E{#buffer} e `Ploss` = P{#free=0}.

## Parâmetros

| Parâmetro | Race-to-Sleep | DVFS | Onde entra | Fonte |
|---|---|---|---|---|
| μ (tarefas/s) | 100 | 60 | Mercury: Definition `serviceMean` = 1/μ | ilustrativo |
| K | 10 | 10 | Mercury: marcas iniciais de `free` | ilustrativo |
| λ (tarefas/s) | 5 a 100 | 5 a 100 | Mercury: Experiment em `arrivalMean` = 1/λ, de 0,01 a 0,2, passo 0,01 | — |
| P_ativo (W) | 40 | 15 | notebook | ilustrativo; P = C·f·V² + P_static (LE SUEUR; HEISER, 2010) |
| P_sleep (W) | 2 | 2 | notebook | ilustrativo |
| Tarifa (R$/kWh) | 0,746 | 0,746 | notebook | média residencial de 2025, sem tributos (MME, 2025) |

O Mercury resolve a fila. Potência e tarifa não mudam a fila, por isso entram depois, no notebook, junto com os valores de `parametros.json`.

## Como reproduzir

### 1. Mercury 7

1. Monte a SPN da tabela acima, ou use `mercury/modelo_rts_dvfs.mry` no Script Editor. Os resultados deste repositório vieram da GUI; o script não foi testado no Mercury.
2. Crie as Definitions `arrivalMean` e `serviceMean` (Double) e use-as no Delay de `generate` e de `service`.
3. Rode *Evaluate > SPN Evaluation > Stationary Analysis* com o método *Direct - GTH*. Marque *Experiment* e preencha: Parameter = `arrivalMean`, mínimo 0,01, máximo 0,2, passo 0,01, todas as métricas.
4. Exporte com *Export results*: `dados/rts.csv` (serviceMean = 0,010) e `dados/dvfs.csv` (serviceMean = 0,016667).

### 2. Notebook

Com Docker:

```bash
docker build -t rts-dvfs-spn .
docker run --rm -p 8888:8888 -v "$PWD":/workspace rts-dvfs-spn
```

Abra o endereço com o token que aparece no log e rode `notebooks/analise_rts_dvfs.ipynb`. No VS Code, *Reopen in Container* usa o `.devcontainer/`. Sem Docker: `pip install -r requirements.txt` e `jupyter lab`.

O notebook grava as tabelas e figuras em `notebooks/resultados/`.

## Métodos

| Etapa | Método | Fonte |
|---|---|---|
| Conferência | CTMC montada no notebook, resolvida pelo GTH e pela solução fechada da M/M/1/K, comparadas ao Mercury | GRASSMANN; TAKSAR; HEYMAN (1985); KLEINROCK (1975) |
| Métricas | X = U·μ; MRT = E{#buffer}/X; E[P] = U·P_ativo + (1 − U)·P_sleep; E_task = E[P]/X; EDP = E_task·MRT | LITTLE (1961); GONZALEZ; HOROWITZ (1996); BARROSO; HÖLZLE (2007) |
| Custo | C_task = E_task·T/3,6·10⁶; C_ano = E[P]·8760·T/1000 | CALLOU et al. (2013) |
| Simulação | eventos discretos, 30 replicações de 20.000 chegadas, aquecimento de 2.000, números aleatórios comuns | LAW (2015) |
| Conferência da simulação | o valor do Mercury deve cair no IC de 95% da média simulada | PINHEIRO et al. (2023); LAW (2015) |
| Hipótese | é melhor ser lebre ou tartaruga? H0: EDP(DVFS) ≤ EDP(Race-to-Sleep); H1: EDP(Race-to-Sleep) < EDP(DVFS); t pareado unilateral por carga, com Holm | LAW (2015); HOLM (1979) |
| Atraso em horas | H_ano = E{#buffer}·8760 tarefa-horas por ano; R$ economizados por hora de espera acrescentada | LITTLE (1961) |
| Sensibilidade | nível de frequência do DVFS, P(f) = P_static + P_dyn·f³, μ(f) = μ_max·f, com e sem limite de MRT | LE SUEUR; HEISER (2010) |


## Código

```text
energia/
  parametros.py   leitura de parametros.json
  mercury.py      leitura do CSV exportado pelo Mercury
  fila.py         gerador da CTMC, GTH e solução fechada da M/M/1/K
  metricas.py     vazão, MRT, potência, energia por tarefa, EDP e custo
  simulacao.py    simulação de eventos discretos com números aleatórios comuns
  estatistica.py  IC t, conferência da simulação, teste t pareado e Holm
  sensibilidade.py  nível de frequência do DVFS
  graficos.py     figuras
notebooks/
  analise_rts_dvfs.ipynb
  resultados/
dados/            CSVs exportados do Mercury
mercury/          script do modelo
```

As referências completas estão em [REFERENCIAS.md](REFERENCIAS.md).
