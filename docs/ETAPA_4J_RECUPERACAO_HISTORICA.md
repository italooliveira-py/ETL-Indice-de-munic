# Etapa 4J — Recuperação de versões históricas e integração bitemporal

## Resultado executivo

A auditoria foi executada em namespace isolada e não modificou o pacote E06, bases publicadas ou estado Git. A investigação recuperou e preservou 5.566 linhas CAPAG provenientes de 16 recursos locais, mas não promoveu nenhuma delas para uma visão histórica as-of: todos os timestamps disponíveis no catálogo são metadados de cadastro/revisão CKAN e não provam a primeira disponibilidade pública. O POC conservador, portanto, retornou zero junções CAPAG válidas.

Esse resultado é deliberadamente mais restritivo que a junção anterior baseada em `created` do CKAN. A junção anterior recuperava 2.368 instrumentos, mas não é evidência suficiente para estimação histórica.

## Inventário

- HEAD preservado: `3bc69511af07b352b11b911b40874da2cff8c8a3`.
- Branch preservada: `feature/transferegov-historico-execucao`.
- Pacote E06 preservado: `dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/`.
- Fontes locais e hashes: `dados/analitico/recuperacao_historica/versoes/4j1a7c9e3b5d0f2e6a8c/hashes_fontes.csv`.
- Nenhum treinamento foi executado.

## CAPAG

O catálogo oficial consultado é o dataset [CAPAG Municípios do Tesouro Transparente](https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios), cuja API é [package_show](https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=capag-municipios). O catálogo local preserva 17 recursos, dos quais 16 XLSX foram normalizados na base existente.

Os campos preservados incluem `ano_base`, `ano_publicacao`, `data_publicacao`, `data_disponibilidade`, `resource_id`, URL, hash original, metodologia, classificação CAPAG e componentes textuais/numéricos. Categorias não foram pontuadas.

O novo artefato `capag_evidencia.csv` separa `valid_time_basis` de `availability_time` e marca os 16 recursos como `indeterminado`, pois `criado_no_ckan`/`atualizado_no_ckan` descrevem o registro do recurso e podem refletir republicações. O arquivo `capag_asof_poc.parquet` contém zero linhas por desenho: apenas disponibilidade comprovada poderia entrar na seleção.

## Outras fontes

- TSE: há somente três referências locais de esquema/posse/totalização; não há resultados municipais completos persistidos. A recuperação deve partir do [portal Dados Abertos do TSE](https://dadosabertos.tse.jus.br/) e preservar datasets, hashes e datas sem inserir dados pessoais desnecessários.
- Transferegov: os históricos e a matriz 4G existentes foram inventariados. `valor_global_assinatura` permanece candidato; esta etapa não comprovou uma série histórica original para o atributo.
- PNCP: nenhuma base histórica persistida foi encontrada. Os endpoints de histórico previstos precisam de uma POC com identificadores públicos antes de qualquer uso analítico.
- SICONFI: os extratos de entrega existentes registram cobertura/entrega, não valores históricos point-in-time. Não foram convertidos em observações fiscais.

## Arquivos novos

- `src/etl_municipal/analitico/recuperacao_historica.py`
- `scripts/gerar_recuperacao_historica_4j.py`
- `tests/analitico/test_recuperacao_historica.py`
- `dados/analitico/recuperacao_historica/versoes/4j1a7c9e3b5d0f2e6a8c/` com manifesto, hashes, evidência CAPAG, POC as-of e pendências.
- `CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4J.md`

## Verificação

- Contratos do módulo: 2 casos manuais aprovados com Python 3.12 x64.
- `pytest`: não executável neste ambiente porque o módulo `pytest` não está instalado; instalação não foi autorizada.
- Verificador E06: `OK`, 5.359 linhas, 223 municípios, zero nulos no alvo, zero divergências de hash, sem treinamento.

## Critério de continuidade

A integração histórica só pode avançar quando cada fonte tiver evidência temporal suficiente para preencher `availability_time` antes da assinatura, hash do recurso preservado, regra de revisão documentada e cobertura por município/ano auditável. Até lá, as variáveis ausentes permanecem ausentes e não entram em uma estimação point-in-time.
