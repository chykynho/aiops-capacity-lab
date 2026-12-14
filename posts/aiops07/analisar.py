"""AIOps 07: episódios por VM com medições reais e controle de telemetria."""
from pathlib import Path
import json
import argparse
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CHAVE = ['cluster', 'vm', 'date']
LIMIAR = 80.0

def ler_dados(base):
    fontes = {}
    for nome in ('cpu', 'mem'):
        df = pd.read_csv(Path(base)/f'{nome}.csv', parse_dates=['date'])
        if df[CHAVE].isna().any().any():
            raise ValueError(f'Chave ausente em {nome}')
        if df.duplicated(CHAVE).any():
            raise ValueError(f'Chave duplicada em {nome}')
        if not df.used_pct.dropna().between(0, 100).all():
            raise ValueError(f'Percentual inválido em {nome}')
        fontes[nome] = df
    return fontes['cpu'], fontes['mem']

def preparar_diario(cpu, mem, limiar=LIMIAR):
    # Uma linha por VM e dia. A grade evidencia lacunas; não cria medições.
    uniao = cpu[CHAVE+['used_pct']].merge(mem[CHAVE+['used_pct']], on=CHAVE,
        how='outer', validate='one_to_one', suffixes=('_cpu', '_mem'))
    datas = pd.date_range(uniao.date.min(), uniao.date.max(), freq='D')
    entidades = uniao[['cluster','vm']].drop_duplicates()
    grade = entidades.merge(pd.DataFrame({'date':datas}), how='cross')
    diario = grade.merge(uniao, on=CHAVE, how='left', validate='one_to_one').sort_values(CHAVE).reset_index(drop=True)
    diario['alerta_cpu'] = diario.used_pct_cpu.ge(limiar)
    diario['alerta_mem'] = diario.used_pct_mem.ge(limiar)
    diario['medidas_completas'] = diario[['used_pct_cpu','used_pct_mem']].notna().all(axis=1)
    alto = diario.alerta_cpu | diario.alerta_mem
    diario['estado_dado'] = np.select([alto, diario.medidas_completas],
        ['ALERTA','NORMAL'], default='INCOMPLETO')
    return diario

def agrupar_episodios(diario):
    linhas = diario.copy()
    linhas['episodio_id'] = ''
    linhas['acao'] = 'SEM_ABERTURA'
    episodios = []
    for (cluster, vm), bloco in linhas.groupby(['cluster','vm'], sort=True):
        ativo = None
        sequencia = 0
        ultimo_estado = None
        for idx, row in bloco.iterrows():
            estado = row.estado_dado
            if estado == 'ALERTA':
                if ativo is None:
                    sequencia += 1
                    ativo = dict(episodio_id=f'{cluster}/{vm}/E{sequencia:03d}',cluster=cluster,vm=vm,
                        inicio_observado=row.date,ultimo_alerta=row.date,normalizacao_observada=pd.NaT,
                        dias_alerta_observados=0,dias_incompletos=0,pico_cpu_pct=np.nan,pico_mem_pct=np.nan,
                        estado_final='ABERTO_NO_FIM',inicio_censurado=(ultimo_estado != 'NORMAL'))
                    linhas.at[idx,'acao'] = 'ABRIR_EPISODIO'
                else:
                    linhas.at[idx,'acao'] = 'ATUALIZAR_EPISODIO'
                ativo['dias_alerta_observados'] += 1
                ativo['ultimo_alerta'] = row.date
                for recurso in ('cpu','mem'):
                    valor = row[f'used_pct_{recurso}']
                    anterior = ativo[f'pico_{recurso}_pct']
                    if pd.notna(valor):
                        ativo[f'pico_{recurso}_pct'] = valor if pd.isna(anterior) else max(anterior,valor)
                ativo['estado_final'] = 'ABERTO_NO_FIM'
                linhas.at[idx,'episodio_id'] = ativo['episodio_id']
            elif estado == 'INCOMPLETO' and ativo is not None:
                ativo['dias_incompletos'] += 1
                ativo['estado_final'] = 'ABERTO_SEM_CONFIRMACAO'
                linhas.at[idx,'episodio_id'] = ativo['episodio_id']
                linhas.at[idx,'acao'] = 'AGUARDAR_TELEMETRIA'
            elif estado == 'NORMAL' and ativo is not None:
                ativo['normalizacao_observada'] = row.date
                ativo['estado_final'] = 'NORMALIZACAO_OBSERVADA'
                linhas.at[idx,'episodio_id'] = ativo['episodio_id']
                linhas.at[idx,'acao'] = 'ENCERRAR_POR_MEDICAO'
                episodios.append(ativo)
                ativo = None
            ultimo_estado = estado
        if ativo is not None:
            episodios.append(ativo)
    colunas = ['episodio_id','cluster','vm','inicio_observado','ultimo_alerta','normalizacao_observada',
               'dias_alerta_observados','dias_incompletos','pico_cpu_pct','pico_mem_pct','estado_final','inicio_censurado']
    return linhas, pd.DataFrame(episodios,columns=colunas)

def simular_lacuna(cpu, mem, diario):
    # Escolha determinística de um dia entre três alertas diários consecutivos.
    escolhido = None
    for (cluster,vm), bloco in diario.groupby(['cluster','vm'],sort=True):
        alerta = bloco.estado_dado.eq('ALERTA').to_numpy()
        candidatos = np.flatnonzero(alerta[:-2] & alerta[1:-1] & alerta[2:])
        if len(candidatos):
            i = int(candidatos[0])+1
            escolhido = (cluster,vm,bloco.iloc[i].date)
            break
    if escolhido is None:
        raise ValueError('Não há três dias consecutivos alertados para o teste de lacuna.')
    cluster,vm,dia = escolhido
    def remover(df):
        mask = df.cluster.eq(cluster) & df.vm.eq(vm) & df.date.eq(dia)
        return df.loc[~mask].copy()
    diario_falha = preparar_diario(remover(cpu),remover(mem))
    log_falha, ep_falha = agrupar_episodios(diario_falha)
    trecho = log_falha.loc[log_falha.cluster.eq(cluster) & log_falha.vm.eq(vm) & log_falha.date.between(dia-pd.Timedelta(days=1),dia+pd.Timedelta(days=1))].copy()
    centro = trecho.loc[trecho.date.eq(dia)].iloc[0]
    assert centro.estado_dado == 'INCOMPLETO'
    assert centro.acao == 'AGUARDAR_TELEMETRIA'
    assert trecho.episodio_id.nunique() == 1
    assert not trecho.acao.eq('ENCERRAR_POR_MEDICAO').any()
    return trecho, dict(vm=vm,dia_removido=dia.strftime('%Y-%m-%d'),acao_no_dia_sem_dados=centro.acao,
        mesmo_episodio_antes_depois=True,normalizacao_falsa=False)

def gerar_graficos(log, episodios, resumo, saida):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
    fig, ax = plt.subplots(figsize=(9,4.8),constrained_layout=True)
    valores = [resumo['dias_vm_alertados'],resumo['episodios']]
    barras = ax.barh(['Dias-VM com alerta','Aberturas de episódio'],valores,color=['#10c8d5','#faad45'])
    ax.bar_label(barras,padding=5)
    ax.set_xlim(0,max(valores)*1.18);ax.set_xlabel('Quantidade no período')
    ax.set_title('Mesmas ocorrências, agrupadas para investigação')
    ax.text(0,-0.30,'Aberturas pela regra didática; não são chamados reais.',transform=ax.transAxes,fontsize=10)
    fig.savefig(saida/'dias_e_episodios.png',dpi=160,bbox_inches='tight');plt.close(fig)
    exemplo = episodios.sort_values(['dias_alerta_observados','vm'],ascending=[False,True]).iloc[0]
    serie = log.loc[log.vm.eq(exemplo.vm) & log.cluster.eq(exemplo.cluster)].copy()
    fig, ax = plt.subplots(figsize=(10,4.7),constrained_layout=True)
    ax.plot(serie.date,serie.used_pct_cpu,label='CPU (%)',color='#0c9fb5')
    ax.plot(serie.date,serie.used_pct_mem,label='Memória (%)',color='#dd7b24')
    ax.axhline(LIMIAR,color='#9d2b36',linestyle='--',label='Limiar didático: 80%')
    ax.set_ylim(0,105);ax.set_ylabel('Utilização (%)');ax.set_title(f'Histórico real com nome fictício: {exemplo.vm}')
    ax.legend(loc='best');fig.autofmt_xdate()
    fig.savefig(saida/'serie_exemplo.png',dpi=160,bbox_inches='tight');plt.close(fig)

def executar(root=None):
    root = Path(root) if root else Path(__file__).resolve().parents[2]
    pasta = root/'posts'/'aiops07'
    saida = pasta/'resultados';saida.mkdir(parents=True,exist_ok=True)
    cpu, mem = ler_dados(pasta/'dados')
    diario = preparar_diario(cpu,mem)
    log, episodios = agrupar_episodios(diario)
    trecho, teste = simular_lacuna(cpu,mem,diario)
    assert log.loc[log.acao.eq('ENCERRAR_POR_MEDICAO'),'estado_dado'].eq('NORMAL').all()
    assert log.acao.eq('ABRIR_EPISODIO').sum() == len(episodios)
    assert episodios.dias_alerta_observados.sum() == log.estado_dado.eq('ALERTA').sum()
    resumo = dict(fonte='RMC_Recursos_vialactea.xlsx / HIST_CPU e HIST_MEM',tipo='medicoes_reais_com_nomes_ficticios',
        periodo_inicio=diario.date.min().strftime('%Y-%m-%d'),periodo_fim=diario.date.max().strftime('%Y-%m-%d'),
        registros_cpu=len(cpu),registros_mem=len(mem),vms=diario.vm.nunique(),limiar_pct=LIMIAR,
        registros_recurso_acima_limiar=int(diario.alerta_cpu.sum()+diario.alerta_mem.sum()),
        dias_vm_alertados=int(diario.estado_dado.eq('ALERTA').sum()),episodios=len(episodios),
        episodios_com_normalizacao=int(episodios.estado_final.eq('NORMALIZACAO_OBSERVADA').sum()),
        episodios_abertos_no_fim=int(episodios.estado_final.ne('NORMALIZACAO_OBSERVADA').sum()),
        dias_vm_incompletos=int(diario.estado_dado.eq('INCOMPLETO').sum()),
        agrupamento_pct=float(100*(1-len(episodios)/max(1,diario.estado_dado.eq('ALERTA').sum()))),
        teste_lacuna=teste,
        observacao='Abertura de episódio é uma regra didática. Não há chamados, incidentes confirmados ou causa raiz identificada.')
    log.to_csv(saida/'diario_com_episodios.csv',index=False)
    episodios.to_csv(saida/'episodios.csv',index=False)
    trecho.to_csv(saida/'teste_lacuna_simulada.csv',index=False)
    (saida/'indicadores.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=2),encoding='utf-8')
    gerar_graficos(log,episodios,resumo,saida)
    print(json.dumps(resumo,ensure_ascii=False,indent=2))
    return log,episodios,resumo

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=None)
    args = parser.parse_args()
    executar(args.root)
