# Relatório — Etapa 3B: reconciliação point-in-time

## A. Semântica do desfecho

O contrato temporal foi confirmado no código `transferegov_temporal.py`: a origem é `data_assinatura`; a janela é de 365 dias; `Y=1` (`desfecho_365=True`) significa ausência de primeiro desembolso positivo até 365 dias; `Y=0` significa primeiro desembolso positivo observado em até 365 dias. Instrumentos com `censurado_365_incompleto` ou `desfecho_365` ausente não entram em classes.

Na visão consolidada há 5.601 instrumentos únicos, dos quais 3.711 maduros e 1.890 censurados. Entre os maduros, 2.840 são `Y=1` (76,53%) e 871 são `Y=0` (23,47%). Não houve inversão nem alteração do contrato.

## B. Disponibilidade temporal SICONFI/Índice Fiscal

O artefato publicado contém `data_corte_indice`, mas todas as 1.115 observações têm `apto_predicao_point_in_time=False` e status retrospectivo. O ano de referência não foi tratado como prova de disponibilidade no início do ano. Assim, as variáveis do Índice Fiscal foram inventariadas, mas classificadas como `nao_verificavel_point_in_time` e não habilitam o benchmark fiscal.

## C. Disponibilidade temporal CAPAG

As publicações foram selecionadas por município usando apenas `data_disponibilidade <= data_previsao`, preservando ano-base, data de publicação, metodologia e `resource_id`. A visão registra a publicação escolhida e mantém ausência quando não havia publicação disponível até o corte.

Dos 3.711 instrumentos maduros, 720 possuem CAPAG disponível até a data de previsão. Publicações posteriores não foram usadas.

## D. Histórico Transferegov

O histórico anterior foi reconstruído de forma estrita: instrumentos anteriores precisam ter assinatura e maturidade anteriores ao corte; eventos financeiros precisam ser anteriores ao corte e associados a instrumentos maduros; o próprio instrumento é excluído. Não são usados eventos futuros, registros de instrumentos imaturos ou o próprio desfecho.

## E. Instrumentos elegíveis

`instrumentos_point_in_time.parquet` possui uma linha por instrumento único, com elegibilidade separada por bloco. A elegibilidade M0/M1 é 3.711 instrumentos maduros com data de origem. A elegibilidade conjunta CAPAG+SICONFI é zero porque o SICONFI/Índice Fiscal ainda não possui disponibilidade point-in-time comprovada. `observacoes_excluidas.parquet` registra os 1.890 censurados e seus motivos, sem descarte silencioso.

## F. Cobertura por bloco

- M0/M1: 3.711/5.601 instrumentos (66,22%).
- CAPAG point-in-time: 720/5.601 (12,86%).
- SICONFI point-in-time: 0/5.601 (0%).
- CAPAG + SICONFI conjunto: 0/5.601 (0%).
- Emendas retrospectivas: excluídas do primeiro benchmark.
- PNCP, TSE e IBGE MUNIC: preservados para avaliação posterior/descritiva.

## G. Proposta de divisão temporal

Foi registrada uma proposta com treino 2020–2021, validação 2022 e teste 2023, embargo de 365 dias e agrupamento por município. A coorte de 2024 não deve ser usada para teste de desfecho completo sem aguardar maturidade. A proposta não foi executada como treinamento e permanece condicionada à validação SICONFI.

## H. Testes e regressões

Os testes específicos da Etapa 3B passaram: semântica do desfecho/censura, CAPAG anterior ao corte e exclusão de eventos futuros/próprios do histórico. A Entrega 3 anterior permanece preservada. Nenhum modelo foi treinado; os erros históricos E05 continuam separados.

## I. Pendências

- **P0:** nenhuma quebra de contrato ou alteração de artefato publicado.
- **P1:** obter evidência histórica de disponibilidade SICONFI/Índice Fiscal ou adotar, com autorização, uma defasagem conservadora explicitamente rotulada como hipótese.
- **P1:** decidir se o benchmark inicial será M0/M1 ou CAPAG-only, dado que a cobertura conjunta fiscal é zero.
- **P2:** avaliação incremental PNCP/TSE e sensibilidade com emendas.

## J. Checkpoint

Namespace: `dados/analitico/reconciliacao_point_in_time/versoes/3b9f4c1e7d2a6b8c9f10/`.

Artefatos: visão por instrumento, tabela de excluídos, matriz de disponibilidade, diagnóstico de cobertura, proposta de splits, blocos M0–M6, dicionário e manifesto com hashes. Nenhum commit, push, merge, rebase, reset, fetch, limpeza, publicação ou treinamento foi executado.

**DESFECHO 365 DIAS:** VALIDADO

**SICONFI POINT-IN-TIME:** BLOQUEADO

**CAPAG POINT-IN-TIME:** PARCIAL

**HISTÓRICO TRANSFEREGOV:** VALIDADO

**INSTRUMENTOS ELEGÍVEIS:** 3.711 para M0/M1; 720 com CAPAG point-in-time; 0 na interseção CAPAG+SICONFI.

**COBERTURA CONJUNTA:** 0/5.601 (0,00%) para o benchmark fiscal conjunto.

**PRONTO PARA REGRESSÃO LOGÍSTICA:** CONDICIONADO

**PRONTO PARA RANDOM FOREST:** CONDICIONADO

**PRONTO PARA VALIDAÇÃO TEMPORAL:** CONDICIONADO

**PRÓXIMA AÇÃO RECOMENDADA:** resolver a disponibilidade histórica do SICONFI/Índice Fiscal ou aprovar formalmente um benchmark inicial M0/M1/CAPAG-only com cobertura e limitações explicitadas.
