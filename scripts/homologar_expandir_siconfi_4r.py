from __future__ import annotations
import hashlib,json,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
from etl_municipal.analitico.ampliacao_historica_siconfi import INDICATOR_COLUMNS,normalize_dca_items,select_asof_observations,build_experimental_matrix

VERSION='4r1a7c9e3b5d0f2e6a8c'; API='https://apidatalake.tesouro.gov.br/ords/cdwhprd/siconfi/tt/dca'; ROOT=Path('dados/analitico/homologacao_contabil_siconfi/versoes')/VERSION
E06=Path('dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet'); Q=Path('dados/analitico/qualificacao_expansao_siconfi/versoes/4q1a7c9e3b5d0f2e6a8c')

def fetch(codes,years):
 raw=ROOT/'siconfi/respostas_brutas'; raw.mkdir(parents=True,exist_ok=True); path=ROOT/'siconfi/manifesto_consultas.csv'; old=pd.read_csv(path) if path.exists() else pd.DataFrame(); rows=[]
 for c in codes:
  for y in years:
   name=f'dca_{c}_{y}.json'; p=raw/name
   if p.exists() and p.stat().st_size:
    h=hashlib.sha256(p.read_bytes()).hexdigest(); hit=old[(old.arquivo==name)&(old.sha256==h)] if not old.empty else old
    if len(hit): rows.append(hit.iloc[-1].to_dict()); continue
   url=f'{API}?id_ente={c}&an_exercicio={y}'; row={'codigo_ibge':c,'ano':y,'url':url,'consultado_em':datetime.now(timezone.utc).isoformat(),'arquivo':name}
   with urllib.request.urlopen(url,timeout=90) as r: data=r.read(); row['status_http']=r.status
   p.write_bytes(data); row.update({'itens':len(json.loads(data).get('items',[])),'sha256':hashlib.sha256(data).hexdigest(),'erro':''}); rows.append(row); time.sleep(1.05)
 out=pd.DataFrame(rows).drop_duplicates(['codigo_ibge','ano'],keep='last'); out.to_csv(path,index=False); return out

def main():
 e06=pd.read_parquet(E06); all_codes=set(e06.codigo_ibge.astype(str).unique()); prior=set(pd.read_csv(Q/'municipios_priorizados.csv').codigo_ibge.astype(str)); codes=sorted(all_codes-prior); ROOT.mkdir(parents=True,exist_ok=True); (ROOT/'siconfi').mkdir(exist_ok=True)
 dem=pd.read_csv(Q/'matriz_demanda.csv'); dem[dem.codigo_ibge.astype(str).isin(codes)].to_csv(ROOT/'matriz_demanda_expansao.csv',index=False); pd.DataFrame({'codigo_ibge':codes}).to_csv(ROOT/'municipios_novos_consultados.csv',index=False)
 q=fetch(codes,[2015,2016]); frames=[pd.read_parquet(Q/'valores_fiscais_normalizados.parquet')]; traces=[]
 for p in sorted((ROOT/'siconfi/respostas_brutas').glob('dca_*.json')):
  f,t=normalize_dca_items(json.loads(p.read_text(encoding='utf-8')),source_file=p.name,source_hash=hashlib.sha256(p.read_bytes()).hexdigest()); frames.append(f); traces.append(t.assign(arquivo=p.name))
 fiscal=pd.concat(frames,ignore_index=True).drop_duplicates(['codigo_ibge','ano_consulta'],keep='last'); fiscal.to_parquet(ROOT/'valores_fiscais_normalizados.parquet',index=False); fiscal.to_csv(ROOT/'valores_fiscais_normalizados.csv',index=False); pd.concat(traces,ignore_index=True).to_csv(ROOT/'dicionario_registros_novos.csv',index=False)
 for s,days in {'S1':120,'S2':123,'S3':150}.items():
  sel=select_asof_observations(fiscal,e06,scenario_days=days); m=build_experimental_matrix(e06,sel,scenario=s); m.to_parquet(ROOT/f'matriz_experimental_{s}.parquet',index=False); rows=[]
  for split,g in m.groupby('split'):
   anyv=g[INDICATOR_COLUMNS].notna().any(axis=1); allv=g[INDICATOR_COLUMNS].notna().all(axis=1); cap=g.proxy_capag_classificacao.notna(); rows.append({'cenario':s,'split':split,'instrumentos':len(g),'qualquer_indicador':int(anyv.sum()),'cinco_indicadores':int(allv.sum()),'capag':int(cap.sum()),'siconfi_capag':int((anyv&cap).sum()),'y1':int(g.loc[anyv,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(g.loc[anyv,'y_1_sem_desembolso_365'].eq(False).sum()),'municipios':int(g.loc[anyv,'codigo_ibge'].nunique())})
  pd.DataFrame(rows).to_csv(ROOT/f'cobertura_{s}.csv',index=False)
 manifest={'etapa':'4R','version':VERSION,'homologacao':'parcial','municipios_referencia':223,'municipios_novos_consultados':len(codes),'consultas_novas':len(q),'http_200':int((q.status_http==200).sum()),'itens_novos':int(q.itens.sum()),'observacoes_combinadas':len(fiscal),'training_executed':False,'e06_modified':False}; (ROOT/'manifesto.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__': main()
