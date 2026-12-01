from __future__ import annotations
import hashlib, json
from pathlib import Path
import pandas as pd

ROOT=Path('dados/analitico/qualificacao_expansao_siconfi/versoes/4q1a7c9e3b5d0f2e6a8c')
IND=['receita_corrente_bruta_realizada','despesa_corrente_liquidada','caixa_equivalentes','restos_pagar_processados_inscritos','restos_pagar_nao_processados_inscritos']

def main():
    e06=pd.read_parquet('dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet')
    q=pd.read_csv(ROOT/'siconfi/manifesto_consultas.csv'); fiscal=pd.read_parquet(ROOT/'valores_fiscais_normalizados.parquet')
    recon=pd.DataFrame([{'codigo_ibge':2515401,'municipio':'não retornado na resposta','exercicio':2017,'url':'https://apidatalake.tesouro.gov.br/ords/cdwhprd/siconfi/tt/dca?id_ente=2515401&an_exercicio=2017','status_http':200,'itens':0,'contas_presentes':0,'etapa_exclusao':'normalização','causa':'resposta HTTP 200 com count=0 e items vazio','classificacao':'resposta vazia'}])
    recon.to_csv(ROOT/'reconciliacao_408_407.csv',index=False)
    pd.DataFrame([
      {'indicador':IND[0],'demonstrativo':'DCA','quadro':'Anexo I-C','conta':'RO1.0.0.0.00.0.0','natureza':'fluxo anual','regra':'selecionar coluna Receitas Brutas Realizadas; não RCL','comparabilidade':'condicionada'},
      {'indicador':IND[1],'demonstrativo':'DCA','quadro':'Anexo I-D','conta':'DO3.0.00.00.00.00','natureza':'fluxo anual','regra':'selecionar Despesas Liquidadas; excluir empenhadas/pagas','comparabilidade':'condicionada'},
      {'indicador':IND[2],'demonstrativo':'DCA','quadro':'Anexo I-AB','conta':'P1.1.1.0.0.00.00','natureza':'estoque em 31/12','regra':'selecionar conta-raiz; não somar filhas','comparabilidade':'condicionada'},
      {'indicador':IND[3],'demonstrativo':'DCA','quadro':'Anexo I-D','conta':'DO3.0.00.00.00.00','natureza':'inscrição anual','regra':'coluna Restos a Pagar Processados; separado','comparabilidade':'condicionada'},
      {'indicador':IND[4],'demonstrativo':'DCA','quadro':'Anexo I-D','conta':'DO3.0.00.00.00.00','natureza':'inscrição anual','regra':'coluna Restos a Pagar Não Processados; separado','comparabilidade':'condicionada'},
    ]).to_csv(ROOT/'dicionario_contabil.csv',index=False)
    pd.DataFrame([{'origem':'2015-2016','destino':'2017-2018','indicador':x,'equivalencia':'mesma conta-raiz e coluna semântica quando presente','status':'condicionada; não comprovada para todos os layouts'} for x in IND]).to_csv(ROOT/'equivalencias_contabeis.csv',index=False)
    inv=q.groupby('ano').agg(municipios=('codigo_ibge','nunique'),consultas=('arquivo','count'),http_200=('status_http',lambda s:int((s==200).sum())),itens=('itens','sum')).reset_index(); vals=fiscal.groupby('ano_consulta').agg(municipios_com_valores=('codigo_ibge','nunique'),observacoes=('codigo_ibge','count')).reset_index().rename(columns={'ano_consulta':'ano'}); inv.merge(vals,on='ano',how='left').to_csv(ROOT/'inventario_exercicios_municipios.csv',index=False)
    contracts=[]
    for s in ['S1','S2','S3']:
      m=pd.read_parquet(ROOT/f'matriz_experimental_{s}.parquet'); anyv=m[IND].notna().any(axis=1); train=m.split.eq('train'); joint=anyv&m.proxy_capag_classificacao.notna()
      contracts += [{'contrato':'F0','cenario':s,'split':'train','ids':int(train.sum()),'suporte':'referencia Transferegov','status':'referencia'}, {'contrato':'F1','cenario':s,'split':'train','ids':int((train&m.proxy_capag_classificacao.notna()).sum()),'suporte':'CAPAG','status':'condicionado temporalmente'}, {'contrato':'F2','cenario':s,'split':'train','ids':int((train&anyv).sum()),'suporte':'SICONFI','status':'condicionado; proxy sem publicação certificada'}, {'contrato':'F3','cenario':s,'split':'train','ids':int((train&joint).sum()),'suporte':'CAPAG + SICONFI','status':'condicionado; não treinável sem qualificação PIT'}]
    pd.DataFrame(contracts).to_csv(ROOT/'contratos_fiscais.csv',index=False)
    (ROOT/'regras_temporais.json').write_text(json.dumps({'S1':120,'S2':123,'S3':150,'base':'fim do exercício + dias','certificacao_publica':False,'nulos_preservados':True},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'README.md').write_text('# Etapa 4Q — Qualificação e expansão SICONFI\n\nNamespace experimental da reconciliação 408/407 e da POC dirigida 2015–2016. Não contém treinamento. As matrizes conservam 5.359 IDs e aplicam seleção as-of com proxies temporais documentadas.\n',encoding='utf-8')
    hashes={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*') if p.is_file() and p.name!='checksums.sha256'}; (ROOT/'checksums.sha256').write_text('\n'.join(f'{h}  {p}' for p,h in sorted(hashes.items()))+'\n',encoding='utf-8')
    print(json.dumps({'files':len(hashes),'fiscal_rows':len(fiscal),'queries':len(q),'training_executed':False}))
if __name__=='__main__': main()
