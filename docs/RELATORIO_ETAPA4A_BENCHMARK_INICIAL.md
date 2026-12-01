# Relatório — Etapa 4A: primeiro benchmark estatístico controlado

## A. Viabilidade do benchmark

O gate foi aprovado para execução exploratória. Foram usados somente M0/M1/M2, sem SICONFI, Índice Fiscal, emendas, IBGE MUNIC ou outras variáveis temporais não comprovadas.

O desfecho permaneceu inalterado: `Y=1` é ausência de desembolso positivo até 365 dias; `Y=0` é desembolso positivo no prazo. Censurados ficaram fora da classificação binária.

## B. Amostras

- Amostra completa M0/M1: 3.711 instrumentos maduros, 223 municípios.
- Amostra CAPAG M2: 720 instrumentos, 204 municípios.
- M2: 595 casos Y=1 e 125 casos Y=0.
- Teste comum CAPAG: 321 instrumentos de 2019, com prevalência 75,39%.

## C. Partições temporais

- Amostra completa: treino 2008–2017, validação 2018, teste 2019.
- Amostra CAPAG: treino 2018, teste 2019; não há período intermediário de validação.
- Não houve sobreposição de instrumentos entre partições.
- O pré-processamento foi ajustado dentro do treino de cada comparação.

A validação temporal é limitada para CAPAG porque a disponibilidade histórica se concentra em 2018–2019.

## D. Modelos

Foram executados Logistic Regression L2 e Random Forest com semente 42, profundidade limitada e `min_samples_leaf=10`. M0 foi a referência de prevalência do treino. Não houve seleção definitiva de modelo nem implantação.

## E. Resultados no teste

Na amostra completa, o M1 logístico apresentou ROC-AUC 0,605 e PR-AUC 0,804, contra 0,500 e 0,754 da prevalência. Porém, o Brier piorou de 0,186 para 0,202. O RF apresentou ROC-AUC 0,533 e Brier 0,207. O ganho de discriminação não é suficiente para declarar superioridade geral.

Na amostra CAPAG, M1 logístico teve ROC-AUC 0,534 e M2 logístico 0,538; o Brier foi 0,205 e 0,205, respectivamente. O RF caiu de ROC-AUC 0,592 no M1 para 0,577 no M2. O acréscimo da CAPAG não demonstrou ganho robusto.

As métricas completas, predições fora da amostra, coeficientes e importâncias estão nos artefatos versionados. O limiar de classificação foi 0,5; ROC-AUC, PR-AUC, Brier e Log Loss foram priorizados, não accuracy isolada.

## F. Contribuição da CAPAG

M1 versus M2 foi comparado na mesma população de 720 instrumentos e nas mesmas partições. A variação foi pequena e inconsistente entre regressão logística e Random Forest. Não há evidência suficiente para atribuir ganho preditivo adicional à CAPAG.

## G. Interpretação e limitações

Coeficientes e importâncias são associações observacionais, não causalidade. A prevalência elevada torna o limiar 0,5 pouco informativo para a classe negativa. O subconjunto CAPAG é temporalmente concentrado e pode não representar todos os municípios ou coortes. Não foram calculados intervalos de incerteza agrupados por município; isso permanece como pendência para uma rodada confirmatória.

## H. Testes

Os testes do benchmark e das bases temporais passaram. A execução final registrou 24 testes relevantes aprovados quando combinada com SICONFI, reconciliação e experimentação. Nenhum erro histórico E05 foi misturado aos resultados.

## I. Pendências

- **P0:** nenhuma quebra de contrato ou alteração de artefato publicado.
- **P1:** ampliar coortes CAPAG temporalmente elegíveis ou recuperar valores fiscais históricos antes de um benchmark confirmatório.
- **P1:** calcular incerteza por município e calibração mais robusta.
- **P2:** avaliar PNCP/TSE e emendas apenas em experimentos posteriores autorizados.

## J. Checkpoint

Namespace: `dados/analitico/benchmark_inicial/versoes/4a7c2e9f1b6d8a0c3e5f/`.

Inclui configuração, partições, IDs das amostras, métricas, predições fora da amostra, interpretações, dicionário, diagnóstico do gate e manifesto com hashes.

**BENCHMARK EXECUTADO:** SIM

**VALIDAÇÃO TEMPORAL:** LIMITADA

**M0 VS M1:** ganho observado em discriminação, mas inconclusivo no conjunto de métricas.

**M1 VS M2 (CAPAG):** não observado de forma robusta.

**REGRESSÃO LOGÍSTICA:** completa — ROC-AUC teste 0,605 no M1; CAPAG M1/M2 0,534/0,538; calibração e Brier limitam a interpretação.

**RANDOM FOREST:** completa — ROC-AUC teste 0,533 no M1 completo; CAPAG M1/M2 0,592/0,577; resultado sensível à amostra temporal.

**MODELO APTO PARA APLICATIVO:** NÃO

**PRÓXIMA AÇÃO RECOMENDADA:** manter os resultados como benchmark exploratório e ampliar a evidência temporal da CAPAG/SICONFI antes de qualquer seleção de modelo ou integração no aplicativo.
