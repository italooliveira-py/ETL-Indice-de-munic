# Relatório — Etapa 4B: auditoria do benchmark e ampliação de coortes

## A. Auditoria do benchmark 4A

As métricas publicadas foram reproduzidas por leitura do manifesto/artefato 4A, sem novo treinamento. A definição de `Y=1`, `Y=0`, data de previsão, pré-processamento, partições e variáveis proibidas permanece documentada no benchmark.

Os resultados confirmados foram: M1 logística ROC-AUC 0,605; M1 Random Forest 0,533; M2 logística 0,538; M2 Random Forest 0,577. Os Brier Scores, PR-AUCs e prevalências permanecem no arquivo `reproducao_4a.csv`.

## B. Restrição encontrada nas coortes

A auditoria identificou que a visão 4A deduplicou `instrumentos.parquet` mantendo o primeiro snapshot por instrumento. Isso preservou corretamente a informação disponível no primeiro corte, mas fez com que instrumentos de origem 2020–2023 fossem tratados como censurados antes de seus snapshots posteriores.

No arquivo temporal original há cinco snapshots por instrumento, até 31/12/2024. A seleção do último snapshot disponível mantém a regra de maturidade de 365 dias e não transforma censurados em eventos artificialmente:

- Benchmark 4A: 3.711 maduros.
- Último snapshot até 2024: 5.359 maduros e 242 censurados.
- Expansão potencial: 1.648 instrumentos maduros.
- Coortes maduras adicionais: 2020=284, 2021=739, 2022=239, 2023=386.
- Coorte 2024: 242 censurados, sem desfecho observável até o corte.

Essa diferença deve ser tratada como correção de desenho da preparação da amostra, não como alteração do contrato temporal.

## C. Coortes e cenários temporais

Com o último snapshot, o cenário ampliado 2008–2019/2020–2021/2022–2023 possui:

- Treino: 3.711 instrumentos, 2.840 Y=1 e 871 Y=0.
- Validação: 1.023 instrumentos, 955 Y=1 e 68 Y=0.
- Teste: 625 instrumentos, 520 Y=1 e 105 Y=0.

Também foram registrados cenários progressivos de 2019 a 2023, sem sobreposição de instrumentos e sem incluir a coorte censurada de 2024.

## D. CAPAG

A CAPAG temporalmente elegível continua restrita às coortes 2018 e 2019: 399 e 321 instrumentos, respectivamente. Não foram utilizadas publicações posteriores ao corte. A cobertura permanece 720 instrumentos maduros, 204 municípios, com categorias A=27, B=114, C=438, D=2 e n.d.=139.

Portanto, a ampliação das coortes completas não amplia automaticamente M2-CAPAG.

## E. M0 e benchmark

M0 foi calculado como prevalência do treino, com probabilidade constante, e comparado apenas dentro da mesma amostra e partição. A melhora de M1 na amostra 4A foi mista: houve ganho de ROC-AUC/PR-AUC na logística, mas piora de Brier; o Random Forest foi instável entre validação e teste.

Não foi feita seleção de modelo nem novo treinamento nesta etapa.

## F. Viabilidade estatística futura

- Regressão logística: viável de forma condicionada após corrigir a seleção do snapshot e repetir validação.
- Random Forest: viável de forma condicionada, com risco de sobreajuste e dependência municipal.
- Sobrevivência: metodologicamente adequada para preservar censura, mas não executada.
- Regressão município-ano: adequada para descrição agregada, não substitui o modelo por instrumento.

## G. Índice descritivo versus estimação

- Produto descritivo municipal: viável de forma condicionada, exibindo período, cobertura, CAPAG, histórico e nulos.
- Indicadores associados ao desfecho: exigem análise estatística e não devem ser apresentados como causais.
- Estimativas preditivas: ainda não aptas para aplicativo; exigem nova rodada com coortes corrigidas, validação temporal e calibração.

## H. Testes

Os testes novos da auditoria passaram. A reprodução numérica das métricas 4A foi confirmada. Nenhum treinamento foi executado, nenhum artefato anterior foi sobrescrito e nenhum erro histórico E05 foi misturado ao diagnóstico.

## I. Pendências

- **P0:** corrigir a seleção de snapshot antes de qualquer novo treinamento.
- **P1:** repetir benchmark com a amostra madura expandida e validar por 2020–2023.
- **P1:** tratar CAPAG separadamente, pois continua limitada a 2018–2019.
- **P2:** analisar sobrevivência e agregação município-ano.

## J. Checkpoint

Namespace: `dados/analitico/auditoria_benchmark/versoes/4b8d1e2f6a9c0b3e5d7f/`.

**BENCHMARK 4A REPRODUZIDO:** SIM

**M0 COMPARÁVEL:** SIM

**COORTES 2020–2024 ELEGÍVEIS:** 2020=284; 2021=739; 2022=239; 2023=386; 2024=0 maduros/242 censurados.

**AMPLIAÇÃO TEMPORAL:** VIÁVEL

**CAPAG COM COBERTURA SUFICIENTE:** CONDICIONADA

**VALIDAÇÃO TEMPORAL ROBUSTA:** CONDICIONADA

**ÍNDICE DESCRITIVO PARA APP:** VIÁVEL

**MODELO PREDITIVO PARA APP:** INVIÁVEL nesta etapa

**PRÓXIMA AÇÃO RECOMENDADA:** corrigir a seleção para o último snapshot observável, autorizar novo benchmark somente depois dessa correção e manter CAPAG como experimento separado.
