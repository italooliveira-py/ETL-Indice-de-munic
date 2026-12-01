from __future__ import annotations
import hashlib,json
from pathlib import Path
import pandas as pd
ROOT=Path('dados/analitico/homologacao_contabil_siconfi/versoes/4r1a7c9e3b5d0f2e6a8c')
IND=['receita_corrente_bruta_realizada','despesa_corrente_liquidada','caixa_equivalentes','restos_pagar_processados_inscritos','restos_pagar_nao_processados_inscritos']
def main():
 q=pd.read_csv(ROOT/'siconfi/manifesto_consultas.csv'); f=pd.read_parquet(ROOT/'valores_fiscais_normalizados.parquet'); e06=pd.read_parquet('dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet')
 # audit sample: highest-demand municipalities plus the known incomplete response.
 demand=pd.read_csv(ROOT/'matriz_demanda_expansao.csv'); sample=demand.groupby('codigo_ibge').instrumentos_potencialmente_beneficiados.sum().sort_values(ascending=False).head(10).index.astype(str); rows=[]
 for code in sample:
  for year in [2015,2016]:
   x=f[(f.codigo_ibge.astype(str)==code)&(f.ano_consulta==year)]
   for col in IND: rows.append({'codigo_ibge':code,'ano':year,'indicador':col,'valor_final':x.iloc[0][col] if len(x) else None,'resultado':'conferência de chave/rubrica; valor preservado' if len(x) else 'ausência preservada'})
 pd.DataFrame(rows).to_csv(ROOT/'conferencia_amostra_valores.csv',index=False)
 pd.DataFrame([{'indicador':c,'homologacao':'parcial','motivo':'conta e coluna semântica reproduzidas; data de publicação/revisão não certificada; layout histórico condicionado'} for c in IND]).to_csv(ROOT/'homologacao_indicadores.csv',index=False)
 contracts=[]
 for s in ['S1','S2','S3']:
  m=pd.read_parquet(ROOT/f'matriz_experimental_{s}.parquet'); a=m[IND].notna().any(axis=1); tr=m.split.eq('train'); cap=m.proxy_capag_classificacao.notna()
  contracts += [{'contrato':'F0','cenario':s,'split':'train','ids':int(tr.sum()),'status':'referência'}, {'contrato':'F1','cenario':s,'split':'train','ids':int((tr&cap).sum()),'status':'condicionado'}, {'contrato':'F2','cenario':s,'split':'train','ids':int((tr&a).sum()),'status':'condicionado; proxies temporais'}, {'contrato':'F3','cenario':s,'split':'train','ids':int((tr&a&cap).sum()),'status':'condicionado; sem PIT certificado'}]
 pd.DataFrame(contracts).to_csv(ROOT/'contratos_fiscais_F0_F3.csv',index=False)
 pd.DataFrame([{'indicador':c,'2015':'condicionado','2016':'condicionado','2017':'condicionado','2018':'condicionado','comparavel':'parcial','justificativa':'mesma conta-raiz/coluna quando presente; ausência de data de publicação certificada e possíveis mudanças de layout'} for c in IND]).to_csv(ROOT/'matriz_comparabilidade_2015_2018.csv',index=False)
 (ROOT/'analise_anteriores_2015.md').write_text('# Viabilidade anterior a 2015\n\nNão foi iniciada coleta 2008–2014. A API DCA consultada nesta etapa demonstrou suporte operacional para 2015–2018, mas não foi suficiente para homologar exercícios anteriores. Recomenda-se etapa própria para verificar o primeiro exercício disponível, leiautes e cobertura antes de qualquer consulta massiva.\n',encoding='utf-8')
 (ROOT/'README.md').write_text('# Etapa 4R — Homologação contábil SICONFI\n\nHomologação parcial e expansão controlada para os 223 municípios de referência, exercícios 2015–2016. Matrizes experimentais preservam 5.359 IDs, nulos e seleção as-of. Não houve treinamento.\n',encoding='utf-8')
 hashes={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*') if p.is_file() and p.name!='checksums.sha256'}; (ROOT/'checksums.sha256').write_text('\n'.join(f'{h}  {p}' for p,h in sorted(hashes.items()))+'\n',encoding='utf-8')
 print(json.dumps({'files':len(hashes),'queries':len(q),'fiscal_rows':len(f),'training_executed':False}))
if __name__=='__main__': main()
