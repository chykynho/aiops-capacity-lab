# RMC AI Labs — AIOps #07

## O alerta repetiu. Você abriria outro chamado?

Este laboratório agrupa ocorrências diárias de CPU e memória em episódios de investigação por VM. Usa medições reais com nomes fictícios e verifica o comportamento da regra quando falta telemetria.

## Continuação da série

O #06 relacionou alertas por VM, host e dia. O #07 acompanha a repetição dos sinais de CPU e memória no tempo, preservando as ocorrências. A edição usa as abas HIST_CPU e HIST_MEM de `RMC_Recursos_vialactea.xlsx`. Os CSVs desta edição são independentes da base sintética `data/public_demo`.

## Dados e método

- 21.199 registros de CPU e 21.199 de memória.
- 241 VMs com identificadores fictícios.
- Período: 12/03/2026 a 10/06/2026.
- Limiar didático: CPU ou memória em 80% ou mais.
- Chave: cluster, VM e data. Duplicidades geram erro.
- Ausências permanecem ausências. Não há preenchimento com zero.

O calendário esperado inclui todas as VMs presentes nas duas abas durante o período inteiro. Lacunas podem refletir falta de coleta ou mudanças no inventário. A grade não mede disponibilidade do serviço.

## Regra de agrupamento

| Situação observada | Ação |
| --- | --- |
| Primeiro alerta sem episódio aberto | Abrir episódio |
| Novo dia de alerta com episódio aberto | Atualizar o episódio e guardar a ocorrência |
| Dados insuficientes para confirmar alerta ou normalidade | Manter episódio aberto e aguardar telemetria |
| CPU e memória observadas abaixo de 80% | Registrar normalização observada e encerrar |
| Histórico termina com episódio aberto | Manter o estado aberto no resultado |

Uma medida alta confirma alerta mesmo que o outro recurso esteja ausente. Normalidade exige as duas medidas. Episódios com lacunas informam quantos dias ficaram sem confirmação. Não presumimos que o uso permaneceu alto durante a lacuna.

## Resultados da configuração de referência

| Indicador | Quantidade |
| --- | ---: |
| Dias-VM com alerta | 3.516 |
| Aberturas de episódio | 149 |
| Episódios com normalização observada | 107 |
| Episódios abertos ao final | 42 |

A comparação usa uma abertura por episódio e um registro por dia-VM alertado. Não são contagens de chamados reais. Todas as ocorrências continuam em `diario_com_episodios.csv`.

![Dias alertados e episódios](posts/aiops07/resultados/dias_e_episodios.png)

## Teste de falha de telemetria

O teste seleciona três dias consecutivos com alerta e remove o dia do meio de uma cópia dos dois recursos. A regra deve marcar INCOMPLETO, executar AGUARDAR_TELEMETRIA e manter a associação ao mesmo episódio. O teste verifica também que o dia continua presente nos dados originais.

O arquivo `teste_lacuna_simulada.csv` contém o trecho usado no teste. A remoção não representa um incidente ocorrido nos servidores.

## Instalar no repositório existente

Copie o conteúdo da pasta `laboratorio` do pacote para a raiz do clone de `chykynho/aiops-capacity-lab`. A estrutura adicionada é:

```text
README_POST_07.md
notebooks/Laboratorio_AIOps_07_Episodios_Alertas.ipynb
posts/aiops07/analisar.py
posts/aiops07/dados/
posts/aiops07/resultados/
```

O pacote não substitui o README principal, o `pyproject.toml` da raiz ou os materiais anteriores. Se estes caminhos do #07 já existirem, compare os arquivos antes de copiar. As dependências já constam no `pyproject.toml` do repositório: pandas, NumPy, Matplotlib e ipykernel, entre outras.

### Linux e WSL2

No terminal Bash:

```bash
cd ~/PythonProjects/aiops_capacity_lab
conda activate aiops
python --version
python -m pip install .
python -m pip check
python posts/aiops07/analisar.py
```

### macOS

Abra a pasta do clone no VS Code e use o terminal Bash integrado, a partir da raiz:

```bash
conda activate aiops
python --version
python -m pip install .
python -m pip check
python posts/aiops07/analisar.py
```

### Windows

Abra a pasta do clone no VS Code e use o terminal PowerShell integrado, a partir da raiz:

```powershell
conda activate aiops
python --version
python -m pip install .
python -m pip check
python .\posts\aiops07\analisar.py
```

### Ambiente e kernel

Use Python 3.12 no ambiente `aiops`. Confira os ambientes com:

```bash
conda env list
```

Somente em uma primeira instalação, se `aiops` não existir, crie-o e volte à instalação acima:

```bash
conda create -n aiops python=3.12 -y
conda activate aiops
```

Os comandos Conda acima valem também no PowerShell. Para registrar o kernel nas três plataformas:

```bash
python -m ipykernel install --user --name aiops --display-name "Python 3.12 (aiops)"
```

Abra o notebook, selecione **Python 3.12 (aiops)**, reinicie o kernel e execute todas as células. Salve o notebook após concluir.

## Evidências

| Arquivo em posts/aiops07/ | Conteúdo |
| --- | --- |
| dados/cpu.csv e dados/mem.csv | Exportações das abas com medições e nomes fictícios |
| dados/fonte.json | Fonte e hashes dos arquivos |
| resultados/indicadores.json | Contagens calculadas |
| resultados/diario_com_episodios.csv | Medições, estados, ações e vínculo com episódios |
| resultados/episodios.csv | Aberturas, normalizações observadas e lacunas |
| resultados/teste_lacuna_simulada.csv | Evidência do teste de ausência de telemetria |
| resultados/*.png | Gráficos calculados pelo código |

## Limites de interpretação

Abertura de episódio é uma regra didática de investigação. Um episódio pode conter problemas diferentes e não confirma incidente, causa raiz ou criticidade. O agrupamento por VM não usa topologia real nem dependências entre serviços.

O início observado pode ocorrer depois do começo real. A normalização observada não determina o instante de recuperação. Dados diários não mostram oscilações dentro do dia. Episódios com lacunas podem unir ocorrências independentes.

Uma implantação operacional precisa preservar novas severidades, mudanças de recurso e regras de escalonamento. Este laboratório não envia notificações, abre chamados nem altera servidores.

## GitHub

Após executar e revisar os resultados, a partir da raiz do clone, os comandos são os mesmos em Bash e PowerShell:

```bash
git status --short
git remote -v
git add README_POST_07.md notebooks/Laboratorio_AIOps_07_Episodios_Alertas.ipynb posts/aiops07
git diff --cached --stat
git commit -m "Adiciona AIOps 07 com episodios de alertas e controle de telemetria"
git push
```

Repositório: https://github.com/chykynho/aiops-capacity-lab
