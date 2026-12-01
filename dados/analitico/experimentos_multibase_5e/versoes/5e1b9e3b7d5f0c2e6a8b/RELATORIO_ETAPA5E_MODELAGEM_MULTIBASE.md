# Relatorio cientifico Etapa 5E

## A. Objetivo
Avaliar valor incremental de TSE e CAPAG sobre Transferegov; SICONFI somente como sensibilidade.

## B-C. Bases e população
E06, 4V, 5A, 5B.1 e 5C; 5.359 instrumentos, 223 municípios, splits preservados e 242 censurados separados.

## D-E. Evidência temporal e métodos
Pipelines sem vazamento, imputação/codificação ajustadas apenas no treino, logística e Random Forest com seeds congeladas.

## F-G. TSE e CAPAG
Resultados E1-E6 estão nos artefatos de métricas, deltas e intervalos; interpretações permanecem condicionadas à validade histórica.

## H. SICONFI
S1-S3 foram mantidos em trilha retrospectiva não-PIT, sem promoção.

## I-K. Populações, modalidades e robustez
Comparações usam IDs comuns por split; análises por modalidade, ano, sementes e bootstrap por município foram geradas quando havia suporte.

## L-M. Limitações e conclusão
O teste foi reutilizado, não é independente; não há causalidade nem modelo aprovado para produção.

## Resumo
{
  "E1_E3_TSE": "executados_condicionados",
  "E4_E6_CAPAG": "executados_condicionados",
  "SICONFI": "executada_sensibilidade_nao_PIT",
  "baselines": [
    "B0_prevalence",
    "B1_modalidade",
    "B2_logistic"
  ],
  "algorithms": [
    "logistic",
    "random_forest"
  ],
  "total_model_fits": 144,
  "test_reused": true,
  "production_model": null,
  "leakage": "not detected in gate; temporal validity limited",
  "training_failures": []
}