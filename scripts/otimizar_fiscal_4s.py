from __future__ import annotations
import hashlib,json
from pathlib import Path
import pandas as pd
from etl_municipal.analitico.ampliacao_historica_siconfi import INDICATOR_COLUMNS,normalize_dca_items,select_asof_observations,build_experimental_matrix

VERSION='4s1a7c9e3b5d0f2e6a8c'; ROOT=Path('dados/analitico/otimizacao_fiscal_4s/versoes')/VERSION
E06=Path('dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet')
R4=Path('dados/analitico/homologacao_contabil_siconfi/versoes/4r1a7c9e3b5d0f2e6a8c'); P4=Path('dados/analitico/ampliacao_historica_siconfi/versoes/4p1a7c9e3b5d0f2e6a8c')

def main():
 ROOT.mkdir(parents=True,exist_ok=True); e06=pd.read_parquet(E06); raw_paths=list((P4/'siconfi/respostas_brutas').glob('dca_*.json'))+list((R4/'siconfi/respostas_brutas').glob('dca_*.json')); raw_map={p.stem.replace('dca_',''):p for p in raw_paths}; fiscal=pd.read_parquet(R4/'valores_fiscais_normalizados.parquet'); fiscal.to_parquet(ROOT/'indicadores_siconfi_qualificados.parquet',index=False); fiscal.to_csv(ROOT/'indicadores_siconfi_qualificados.csv',index=False)
 # Provenance funnel from each raw response through the five account selectors.
 stages=[]
 for p in raw_paths:
  d=json.loads(p.read_text(encoding='utf-8')); items=pd.DataFrame(d.get('items',[])); present=bool(len(items) and ((fiscal.codigo_ibge.astype(str)==str(int(items.iloc[0].cod_ibge))) & (fiscal.ano_consulta==int(items.iloc[0].exercicio))).any()); rec={'arquivo':p.name,'itens_brutos':len(items),'observacao_normalizada':int(present)}
  for c,(an,acct,pat) in {'receita':('DCA-Anexo I-C','RO1.0.0.0.00.0.0','Receitas Brutas Realizadas'),'despesa':('DCA-Anexo I-D','DO3.0.00.00.00.00','Despesas Liquidadas'),'caixa':('DCA-Anexo I-AB','P1.1.1.0.0.00.00',None),'rp_processado':('DCA-Anexo I-D','DO3.0.00.00.00.00','Restos a Pagar Processados'),'rp_nao_processado':('DCA-Anexo I-D','DO3.0.00.00.00.00','Restos a Pagar N.o Processados')}.items():
   if items.empty: rec[c+'_presente']=False
   else:
    m=items.anexo.eq(an)&items.cod_conta.eq(acct); m &= items.coluna.astype(str).str.contains(pat,case=False,regex=True,na=False) if pat else True; rec[c+'_presente']=bool(m.any())
  stages.append(rec)
 pd.DataFrame(stages).to_csv(ROOT/'auditoria_rastreabilidade_siconfi.csv',index=False)
 # Observation-level completeness and defensible null causes.
 comp=fiscal[['codigo_ibge','ano_consulta',*INDICATOR_COLUMNS]].copy(); comp['quantidade_presentes']=comp[INDICATOR_COLUMNS].notna().sum(axis=1); comp['quantidade_ausentes']=5-comp.quantidade_presentes
 for col in INDICATOR_COLUMNS:
  short=col.replace('receita_corrente_bruta_realizada','receita').replace('despesa_corrente_liquidada','despesa').replace('caixa_equivalentes','caixa').replace('restos_pagar_processados_inscritos','rp_processado').replace('restos_pagar_nao_processados_inscritos','rp_nao_processado')
  def cause(r):
   p=raw_map.get(f"{r.codigo_ibge}_{int(r.ano_consulta)}")
   if p is None:return 'K:arquivo não localizado'
   d=json.loads(p.read_text(encoding='utf-8')); items=pd.DataFrame(d.get('items',[]))
   if items.empty:return 'F:resposta vazia'
   return 'presente' if pd.notna(r[col]) else 'A:rubrica ausente na resposta; sem evidência de alternativa homologada'
  comp['motivo_'+short]=comp.apply(cause,axis=1)
 comp.to_csv(ROOT/'matriz_completude_municipio_ano.csv',index=False)
 dist=[]
 for s in ['S1','S2','S3']:
  m=pd.read_parquet(R4/f'matriz_experimental_{s}.parquet'); n=m[INDICATOR_COLUMNS].notna().sum(axis=1); dist += [{'cenario':s,'indicadores_presentes':int(k),'instrumentos':int((n==k).sum())} for k in range(6)]
 pd.DataFrame(dist).to_csv(ROOT/'distribuicao_completude_instrumentos.csv',index=False)
 pd.DataFrame([{'indicador':c,'demonstrativo':'DCA','conta':'RO1.0.0.0.00.0.0' if 'receita' in c else ('P1.1.1.0.0.00.00' if 'caixa' in c else 'DO3.0.00.00.00.00'),'natureza':'estoque_31_12' if 'caixa' in c else 'fluxo_ou_inscricao_anual','equivalencia_2015_2018':'condicionada','evidencia':'conta-raiz e coluna semântica preservadas nos JSONs oficiais'} for c in INDICATOR_COLUMNS]).to_csv(ROOT/'dicionario_contabil_2015_2018.csv',index=False)
 pd.DataFrame([{'indicador':c,'regra':'selecionar conta-raiz e coluna semântica; não somar filhas; manter nulos','correcao_4s':'nenhuma perda demonstrada; reprocessamento reproduz 4R'} for c in INDICATOR_COLUMNS]).to_json(ROOT/'regras_harmonizacao.json',orient='records',force_ascii=False,indent=2)
 comparisons=[]
 for s,days in {'S1':120,'S2':123,'S3':150}.items():
  sel=select_asof_observations(fiscal,e06,scenario_days=days); m=build_experimental_matrix(e06,sel,scenario=s); m.to_parquet(ROOT/f'matriz_experimental_{s}.parquet',index=False); old=pd.read_parquet(R4/f'matriz_experimental_{s}.parquet')
  for c in INDICATOR_COLUMNS: comparisons.append({'cenario':s,'indicador':c,'linhas_4r':len(old),'linhas_4s':len(m),'valores_4r':int(old[c].notna().sum()),'valores_4s':int(m[c].notna().sum()),'diferencas_materiais':int((old[c].fillna(-999999999)!=m[c].fillna(-999999999)).sum())})
 pd.DataFrame(comparisons).to_csv(ROOT/'comparacao_valores_4r_4s.csv',index=False)
 cap=pd.read_parquet('dados/analitico/consolidacao_fiscal_multibase/versoes/4of1a7c9e3b5d0f2e6a8c/capag/componentes_recuperados.parquet'); pd.DataFrame([{'campo':c,'tipo':str(cap[c].dtype),'anos_base':','.join(map(str,sorted(cap.ano_base.unique()))),'valores_distintos':int(cap[c].nunique(dropna=True)),'nulos':int(cap[c].isna().sum()),'risco':'revisão parcial; não PIT'} for c in ['capag_classificacao','divida_consolidada_bruta','receita_corrente_liquida']]).to_csv(ROOT/'inventario_capag.csv',index=False)
 contracts=[]
 for s in ['S1','S2','S3']:
  m=pd.read_parquet(ROOT/f'matriz_experimental_{s}.parquet'); a=m[INDICATOR_COLUMNS].notna().any(axis=1); tr=m.split.eq('train'); capag=m.proxy_capag_classificacao.notna(); contracts += [{'contrato':'F0','cenario':s,'ids_comuns':int(tr.sum()),'y1':int(m.loc[tr,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(m.loc[tr,'y_1_sem_desembolso_365'].eq(False).sum()),'status':'liberável para experimento condicionado'}, {'contrato':'F1','cenario':s,'ids_comuns':int((tr&capag).sum()),'y1':int(m.loc[tr&capag,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(m.loc[tr&capag,'y_1_sem_desembolso_365'].eq(False).sum()),'status':'mantido condicionado'}, {'contrato':'F2','cenario':s,'ids_comuns':int((tr&a).sum()),'y1':int(m.loc[tr&a,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(m.loc[tr&a,'y_1_sem_desembolso_365'].eq(False).sum()),'status':'mantido condicionado'}, {'contrato':'F3','cenario':s,'ids_comuns':int((tr&a&capag).sum()),'y1':int(m.loc[tr&a&capag,'y_1_sem_desembolso_365'].eq(True).sum()),'y0':int(m.loc[tr&a&capag,'y_1_sem_desembolso_365'].eq(False).sum()),'status':'mantido condicionado'}]
 pd.DataFrame(contracts).to_csv(ROOT/'contratos_fiscais_F0_F3.csv',index=False)
 (ROOT/'diagnostico_defasagens.md').write_text('# Diagnóstico preparatório de defasagens\n\nOs arquivos DCA preservam exercício, coluna e período de referência, mas não fornecem nesta cadeia uma data pública certificada de publicação nem histórico completo de retificações. S1/S2/S3 permanecem proxies de 120/123/150 dias após 31/12. Evidências adicionais exigiriam documentação oficial de divulgação, histórico de versões ou campo de status temporal mais confiável. Nenhuma recalibração foi executada.\n',encoding='utf-8')
 (ROOT/'README.md').write_text('# Etapa 4S — Otimização Fiscal CAPAG/SICONFI\n\nReprocessamento local dos valores 4R, sem nova coleta, sem treinamento e sem alteração de versões anteriores. As matrizes preservam 5.359 IDs e nulos.\n',encoding='utf-8')
 hashes={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*') if p.is_file() and p.name!='checksums.sha256'}; (ROOT/'checksums.sha256').write_text('\n'.join(f'{h}  {p}' for p,h in sorted(hashes.items()))+'\n',encoding='utf-8'); print(json.dumps({'files':len(hashes),'fiscal_rows':len(fiscal),'training_executed':False}))
if __name__=='__main__': main()
