"""AIOps #06 — correlação multivariada de alertas sintéticos, sem causalidade presumida."""
from pathlib import Path
import json
import pandas as pd

def executar(root=None):
    root=Path(root) if root else Path(__file__).resolve().parents[2]
    base=root/'data'/'public_demo'
    saida=root/'posts'/'aiops06'/'resultados'
    saida.mkdir(parents=True,exist_ok=True)
    nomes={'cpu_acima_th':'CPU','mem_acima_th':'Memória','disk_vms_acima_th':'Disco'}
    inventario=pd.read_csv(base/'vms_inventario.csv')
    assert inventario.vm.is_unique, 'Inventário possui VMs repetidas'
    assert len(inventario)==253, 'Esta versão pública deve manter 253 VMs'
    partes=[]
    for arq, recurso in nomes.items():
        df=pd.read_csv(base/f'{arq}.csv')
        df['recurso']=recurso
        partes.append(df)
    eventos=pd.concat(partes,ignore_index=True)
    eventos=eventos.merge(inventario,on='vm',validate='many_to_one')
    eventos['dia']=pd.to_datetime(eventos.timestamp,errors='raise').dt.strftime('%Y-%m-%d')
    assert eventos[['vm','dia','recurso']].notna().all().all()
    eventos.to_csv(saida/'eventos_sinteticos.csv',index=False)
    vm_dia=eventos.groupby(['vm','dia']).recurso.nunique()
    host_dia=eventos.groupby(['host','dia']).agg(vms=('vm','nunique'),recursos=('recurso','nunique'),eventos=('vm','size')).reset_index()
    host_dia['coocorrencia_vms']=host_dia.vms>=2
    host_dia['coocorrencia_multirrecurso']=(host_dia.vms>=2)&(host_dia.recursos>=2)
    host_dia['triagem']=host_dia.apply(lambda r:'Investigar contexto do host' if r.coocorrencia_multirrecurso else ('Correlacionar VMs do host' if r.coocorrencia_vms else 'Analisar evento individual'),axis=1)
    host_dia=host_dia.sort_values(['coocorrencia_multirrecurso','vms','recursos','eventos'],ascending=False)
    host_dia.to_csv(saida/'triagem_hosts.csv',index=False)
    resumo={'fonte':'data/public_demo (100% sintética)','vms_inventario':len(inventario),'hosts_inventario':inventario.host.nunique(),'vms_com_alerta':eventos.vm.nunique(),'eventos_recurso':len(eventos),'eventos_por_recurso':eventos.recurso.value_counts().reindex(['CPU','Memória','Disco']).fillna(0).astype(int).to_dict(),'vm_dia_multirrecurso':int((vm_dia>=2).sum()),'host_dia_duas_ou_mais_vms':int(host_dia.coocorrencia_vms.sum()),'host_dia_duas_ou_mais_vms_e_recursos':int(host_dia.coocorrencia_multirrecurso.sum()),'observacao':'Eventos = linhas dos CSVs de limiares; não representam incidentes confirmados. Coocorrência por dia e host não comprova dependência nem causa raiz.'}
    (saida/'indicadores.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(resumo,ensure_ascii=False,indent=2))
    return eventos,host_dia,resumo

if __name__=='__main__':executar()
