# 🤖 RMC AI Labs | AIOps #06 — Correlação Multivariada de Alertas

![Python](https://img.shields.io/badge/Python-3.12-blue) ![AIOps](https://img.shields.io/badge/AIOps-Alert_Correlation-08b6c7) ![Dados](https://img.shields.io/badge/dados-100%25_sint%C3%A9ticos-success) ![Revisão](https://img.shields.io/badge/decis%C3%A3o-humana-lightgrey)

> **Objetivo:** investigar sinais de CPU, memória e disco relacionados à mesma VM, host e dia — sem afirmar que a simultaneidade demonstra causa raiz.

## 🧭 A trilha da série

| Lab | Tema | Papel na investigação |
|---|---|---|
| #01 | PCA / K-Means | Conhecer perfis de utilização |
| #02 | Isolation Forest | Detectar comportamentos incomuns |
| #03 | Priorização | Organizar sinais e limiares |
| #04 | Análise temporal | Comparar comportamento ao longo do tempo |
| #05 | Persistência de anomalias | Acompanhar alertas entre janelas |
| **#06** | **Correlação por VM, host e dia** | **Investigar alertas relacionados** |

## 📊 Resultados reproduzidos

| Indicador | Valor |
|---|---:|
| VMs inventariadas | **253** |
| Hosts | **12** |
| Registros de limiar | **167** |
| VMs com pelo menos um registro | **43** |
| Registros de CPU / memória / disco | 7 / 22 / 138 |
| VM/dia com múltiplos recursos | 1 |
| Host/dia com 2+ VMs sinalizadas | **28** |
| Host/dia com 2+ VMs e 2+ recursos | **12** |

> Dados provenientes exclusivamente de `data/public_demo/` no repositório. Cada linha de limiar é um evento da demonstração; não equivale a um incidente de produção. Os históricos têm granularidade de um dia.

## 🔎 Como o método funciona

```text
CSV de limiares → Inventário VM/host → Agrupamento por dia
                  ↘ Mesma VM e 2 recursos → investigar VM
                  ↘ Mesmo host e 2 VMs → correlacionar contexto
                  ↘ Mesmo host, 2 VMs e 2 recursos → investigar contexto do host
                  ↘ Evento isolado → analisar individualmente
```

![Registros por recurso](posts/aiops06/resultados/alertas_por_recurso.png)

![Coocorrências](posts/aiops06/resultados/coocorrencias.png)

## 🗂️ Conteúdo público

| Arquivo | Função |
|---|---|
| `notebooks/Laboratorio_AIOps_06_Correlacao_Multivariada.ipynb` | Aula executável e comentada |
| `posts/aiops06/analisar.py` | Script reproduzível |
| `posts/aiops06/resultados/indicadores.json` | Valores agregados |
| `posts/aiops06/resultados/triagem_hosts.csv` | Lista de investigação **sintética** |
| `posts/aiops06/resultados/*.png` | Gráficos calculados |

## ▶️ Executar (sem sobrescrever arquivos antigos)

As instruções a seguir assumem um clone existente do projeto e Python 3.12 com dependências do `pyproject.toml` **já instalado** (`python -m pip install .`). O pacote de publicação não inclui nem substitui `README.md` principal ou `pyproject.toml`.

**Linux / WSL2 Ubuntu**

```bash
cd ~/PythonProjects/aiops_capacity_lab
unzip -n ~/Downloads/RMC_AIOps_06_2026-11-16.zip -d .
conda activate aiops
python posts/aiops06/analisar.py
```

**macOS (Terminal)**

```bash
cd ~/PythonProjects/aiops_capacity_lab
unzip -n ~/Downloads/RMC_AIOps_06_2026-11-16.zip -d .
conda activate aiops
python posts/aiops06/analisar.py
```

**Windows (PowerShell)**

```powershell
Set-Location C:\Projetos\aiops_capacity_lab
Expand-Archive -LiteralPath "$HOME\Downloads\RMC_AIOps_06_2026-11-16.zip" -DestinationPath "$HOME\Downloads\AIOps06_temp" -Force
Copy-Item "$HOME\Downloads\AIOps06_temp\notebooks\Laboratorio_AIOps_06_Correlacao_Multivariada.ipynb" .\notebooks\ -ErrorAction Stop
Copy-Item "$HOME\Downloads\AIOps06_temp\posts\aiops06" .\posts\ -Recurse -ErrorAction Stop
python .\posts\aiops06\analisar.py
```

No Windows, confira se `posts/aiops06/` não existe antes de copiar: `Copy-Item` pode mesclar pastas; para **não sobrescrever**, faça extração em pasta temporária e revise os arquivos antes da cópia. Use seu ambiente Python 3.12 e dependências do projeto. `conda activate aiops` se esse ambiente estiver disponível.

**Notebook:** abra com VS Code/Jupyter, selecione Python (`aiops`), execute todas as células.

## 🔒 Privacidade e limites

- Use **somente** `data/public_demo/` para reproduzir o experimento público.
- Nunca faça `git add .` com bases privadas no repositório.
- Um mesmo dia não significa mesmo instante; um mesmo host não prova falha dele.
- Não há integração automática com VMware, alteração de recurso, descoberta causal ou abertura de ticket.
- Criticidade e contexto do serviço devem ser avaliados por pessoas.

## 🚀 RMC AI Labs
Predict. Optimize. Evolve.
