"""Reconciliação 4P e POC dirigida 2015-2016 da Etapa 4Q."""
from __future__ import annotations
import argparse, hashlib, json, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from etl_municipal.analitico.ampliacao_historica_siconfi import INDICATOR_COLUMNS, normalize_dca_items, select_asof_observations, build_experimental_matrix

VERSION='4q1a7c9e3b5d0f2e6a8c'; API='https://apidatalake.tesouro.gov.br/ords/cdwhprd/siconfi/tt/dca'; SCENARIOS={'S1':120,'S2':123,'S3':150}
ROOT=Path('dados/analitico/qualificacao_expansao_siconfi/versoes')/VERSION
E06=Path('dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet')

def demand(e06: pd.DataFrame) -> pd.DataFrame:
    train=e06[e06.split.eq('train')].copy(); train['data_assinatura']=pd.to_datetime(train.data_assinatura)
    rows=[]
    for code, frame in train.groupby('codigo_ibge'):
        for year in [2015,2016]:
            eligible=frame[frame.data_assinatura >= pd.Timestamp(f'{year+1}-04-30')]
            rows.append({'codigo_ibge':str(code),'exercicio_fiscal':year,'instrumentos_potencialmente_beneficiados':len(eligible),'primeira_assinatura_elegivel':eligible.data_assinatura.min() if len(eligible) else pd.NaT})
    return pd.DataFrame(rows)

def collect(codes, years, raw, path):
    raw.mkdir(parents=True,exist_ok=True); old=pd.read_csv(path) if path.exists() else pd.DataFrame(); rows=[]
    for code in codes:
        for year in years:
            name=f'dca_{code}_{year}.json'; p=raw/name
            if p.exists() and p.stat().st_size:
                digest=hashlib.sha256(p.read_bytes()).hexdigest(); hit=old[(old.arquivo==name)&(old.sha256==digest)] if not old.empty else old
                if len(hit): rows.append(hit.iloc[-1].to_dict()); continue
            url=f'{API}?id_ente={code}&an_exercicio={year}'; row={'codigo_ibge':code,'ano':year,'url':url,'consultado_em':datetime.now(timezone.utc).isoformat(),'arquivo':name}
            with urllib.request.urlopen(url,timeout=90) as resp: data=resp.read(); row['status_http']=resp.status
            p.write_bytes(data); payload=json.loads(data); row.update({'itens':len(payload.get('items',[])),'sha256':hashlib.sha256(data).hexdigest(),'erro':''}); rows.append(row); time.sleep(1.05)
    out=pd.DataFrame(rows).drop_duplicates(['codigo_ibge','ano'],keep='last'); out.to_csv(path,index=False); return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--collect',action='store_true'); args=ap.parse_args(); ROOT.mkdir(parents=True,exist_ok=True); (ROOT/'siconfi').mkdir(exist_ok=True)
    e06=pd.read_parquet(E06); dem=demand(e06); dem.to_csv(ROOT/'matriz_demanda.csv',index=False)
    priority=dem.groupby('codigo_ibge').instrumentos_potencialmente_beneficiados.sum().sort_values(ascending=False).head(20).index.astype(str).tolist(); pd.DataFrame({'codigo_ibge':priority}).to_csv(ROOT/'municipios_priorizados.csv',index=False)
    if args.collect: q=collect(priority,[2015,2016],ROOT/'siconfi/respostas_brutas',ROOT/'siconfi/manifesto_consultas.csv')
    else: q=pd.read_csv(ROOT/'siconfi/manifesto_consultas.csv')
    base=Path('dados/analitico/ampliacao_historica_siconfi/versoes/4p1a7c9e3b5d0f2e6a8c/siconfi'); frames=[]; traces=[]
    for p in sorted((base/'respostas_brutas').glob('dca_*.json'))+(sorted((ROOT/'siconfi/respostas_brutas').glob('dca_*.json'))):
        f,t=normalize_dca_items(json.loads(p.read_text(encoding='utf-8')),source_file=p.name,source_hash=hashlib.sha256(p.read_bytes()).hexdigest()); frames.append(f); traces.append(t.assign(arquivo=p.name))
    fiscal=pd.concat(frames,ignore_index=True).drop_duplicates(['codigo_ibge','ano_consulta'],keep='last'); fiscal.to_parquet(ROOT/'valores_fiscais_normalizados.parquet',index=False); pd.concat(traces,ignore_index=True).to_csv(ROOT/'dicionario_contabil_registros.csv',index=False)
    for s,days in SCENARIOS.items():
        selected=select_asof_observations(fiscal,e06,scenario_days=days); matrix=build_experimental_matrix(e06,selected,scenario=s); matrix.to_parquet(ROOT/f'matriz_experimental_{s}.parquet',index=False)
        rows=[]
        for split,g in matrix.groupby('split'):
            anyv=g[INDICATOR_COLUMNS].notna().any(axis=1); allv=g[INDICATOR_COLUMNS].notna().all(axis=1); cap=g.proxy_capag_classificacao.notna()
            rows.append({'cenario':s,'split':split,'instrumentos':len(g),'qualquer_siconfi':int(anyv.sum()),'cinco_indicadores':int(allv.sum()),'com_capag':int(cap.sum()),'siconfi_capag':int((anyv&cap).sum()),'y1':int(g.loc[anyv,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(g.loc[anyv,'y_1_sem_desembolso_365'].eq(False).sum()),'municipios':int(g.loc[anyv,'codigo_ibge'].nunique())})
        pd.DataFrame(rows).to_csv(ROOT/f'cobertura_{s}.csv',index=False)
    manifest={'etapa':'4Q','version':VERSION,'consultas_4p_reconciliadas':408,'observacoes_4p':407,'municipios_priorizados':len(priority),'consultas_poc':len(q),'http_200':int((q.status_http==200).sum()),'itens_poc':int(q.itens.sum()),'training_executed':False,'e06_modified':False}
    (ROOT/'manifesto.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__': main()
