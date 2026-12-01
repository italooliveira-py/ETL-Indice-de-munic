# Relatório Etapa 4S.1 — Reconciliação Final das Contagens Fiscais

**CAUSA DA INCONSISTÊNCIA:** `1.574`/`1.554` foram contagens `n_any` no treino; `273` é `n_all` no treino; `1.622` foi calculado sobre todos os 5.359 instrumentos, sem filtrar a partição de treinamento. O valor 1.622 foi apresentado indevidamente como contagem do treino.

**ERRO LOCALIZADO EM:** agregação/relatório. As matrizes 4S estão corretas e não foram alteradas.

**S1 TREINO — ALGUM INDICADOR:** 1.574.

**S1 TREINO — CINCO INDICADORES:** 273.

**S2 TREINO — ALGUM INDICADOR:** 1.574.

**S2 TREINO — CINCO INDICADORES:** 273.

**S3 TREINO — ALGUM INDICADOR:** 1.554.

**S3 TREINO — CINCO INDICADORES:** 273.

**COBERTURA CONJUNTA CAPAG/SICONFI:** no treino, S1=718, S2=718 e S3=718 IDs comuns; os contratos reconciliados informam também classes e municípios.

**CONTRATOS FISCAIS:** F0 liberável para experimento condicionado; F1, F2 e F3 mantidos condicionados por limitações temporais e de cobertura.

**VALORES DAS MATRIZES ALTERADOS:** não.

**E06 PRESERVADO:** sim. A população direta é 5.359 IDs, com 3.711 treino, 1.023 validação e 625 teste; alvo não nulo e sem duplicidades.

**TESTES:** recalculados diretamente das matrizes, sem contagens agregadas. Para cada cenário e partição foram verificadas as quatro identidades solicitadas: `n_all <= n_any <= total`, `n_any+n_zero=total`, soma de `n_1..n_5=n_any` e `n_5=n_all`. Checksums e integridade E06 aprovados. `pytest` não foi necessário para esta reconciliação e permanece indisponível no ambiente.

**PRONTO PARA ETAPA 4T:** sim, condicionado à adoção das contagens corrigidas no relatório operacional. Nenhuma matriz ou versão anterior precisa ser modificada.

## Contagens completas

As contagens por cenário, partição e cardinalidade estão em `cobertura_recalculada.csv` e `distribuicao_completude.csv`. Na validação e no teste, todos os instrumentos possuem ao menos um indicador; portanto, essas populações não devem ser misturadas com o treino.
