# RELATÓRIO ETAPA 5T — VIABILIDADE TEAE

## Resumo populacional

- Instrumentos analisados: **5601**.
- Municípios: **223**.
- Registros administrativos: **154567**.
- Estados candidatos: **10**, divididos em TEAE-P, TEAE-PT e TEAE-PC.
- Episódios D1: **55260**, completos: **11058**.
- Episódios D2: **51544**, completos: **7342**.
- Assinaturas 5N reconciliadas: **5601**; conflitos: **0**.

## Método

D1 mede intervalos por estado candidato. D2 consolida estados candidatos consecutivos da mesma fase sem atravessar estado não candidato, ambiguidade ou data inválida. Repetições não geram novos episódios. Saídas ausentes não recebem duração zero. As três fases permanecem separadas.

## Cobertura dos estados

| phase | state_original | n_instrumentos_presenca | n_episodios_d1 | n_episodios_d1_completos | cobertura_presenca_percentual | cobertura_duracao_percentual |
| --- | --- | --- | --- | --- | --- | --- |
| TEAE-P | PROPOSTA_EM_ANALISE | 5392 | 7406 | 1203 | 96.26852347795037 | 17.01481878236029 |
| TEAE-P | PROPOSTA_COMPLEMENTADA_EM_ANALISE | 3770 | 7385 | 1139 | 67.30940903410105 | 18.121763970719513 |
| TEAE-P | PROPOSTA_ENVIADA_ANALISE | 5249 | 7692 | 613 | 93.71540796286378 | 10.391001606855918 |
| TEAE-P | PROPOSTA_COMPLEMENTADA_ENVIADA_ANALISE | 3790 | 7575 | 1061 | 67.66648812712016 | 16.12212104981253 |
| TEAE-PT | PLANO_TRABALHO_EM_ANALISE | 3809 | 6639 | 2464 | 68.00571326548831 | 42.8673451169434 |
| TEAE-PT | PLANO_TRABALHO_COMPLEMENTADO_EM_ANALISE | 1721 | 2522 | 327 | 30.726655954293875 | 5.213354758078915 |
| TEAE-PT | PLANO_TRABALHO_COMPLEMENTADO_ENVIADO_ANALISE | 1682 | 2466 | 238 | 30.030351722906623 | 3.7671844313515446 |
| TEAE-PC | PRESTACAO_CONTAS_EM_ANALISE | 3527 | 5687 | 1167 | 62.970898053918944 | 18.2467416532762 |
| TEAE-PC | PRESTACAO_CONTAS_ENVIADA_ANALISE | 3632 | 4891 | 1932 | 64.84556329226923 | 31.74433136939832 |
| TEAE-PC | PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE | 2686 | 2997 | 914 | 47.955722192465636 | 15.372254954472417 |

## Durações por fase — D2

| definition | unit_type | unit | n_episodios_completos | n_instrumentos | media_dias | mediana_dias | desvio_padrao_dias | p10_dias | p25_dias | p75_dias | p90_dias | p95_dias | min_dias | max_dias | amplitude_interquartil_dias | n_gt_30 | n_gt_90 | n_gt_180 | n_gt_365 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D2 | fase | TEAE-P | 2897 | 2025 | 105.55471177079738 | 12.0 | 376.7393747462291 | 2.0 | 4.0 | 43.0 | 166.4000000000001 | 474.59999999999945 | 1.0 | 3609.0 | 39.0 | 872 | 450 | 286 | 173 |
| D2 | fase | TEAE-PC | 1609 | 1359 | 250.5264139216905 | 35.0 | 511.05115622921164 | 2.0 | 10.0 | 235.0 | 807.0000000000002 | 1191.1999999999998 | 1.0 | 4264.0 | 225.0 | 834 | 546 | 433 | 334 |
| D2 | fase | TEAE-PT | 2836 | 2604 | 23.954866008462623 | 8.0 | 66.74484364114168 | 1.0 | 4.0 | 18.0 | 56.0 | 120.0 | 1.0 | 2041.0 | 14.0 | 445 | 196 | 52 | 6 |

## D1 versus D2

| phase | metric | D1 | D2 | interpretation |
| --- | --- | --- | --- | --- |
| TEAE-P | episodios_identificados | 30058.0 | 28939.0 | alternatives descriptive; no definitive selection |
| TEAE-P | instrumentos_cobertos | 5567.0 | 5567.0 | alternatives descriptive; no definitive selection |
| TEAE-P | mediana_duracao | 7.0 | 12.0 | alternatives descriptive; no definitive selection |
| TEAE-P | p90 | 103.0 | 166.4000000000001 | alternatives descriptive; no definitive selection |
| TEAE-P | tempo_acumulado | 312388.0 | 305792.0 | alternatives descriptive; no definitive selection |
| TEAE-P | ambiguidades | 20545.0 | 20545.0 | alternatives descriptive; no definitive selection |
| TEAE-P | casos_sem_saida | 49.0 | 49.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | episodios_identificados | 11627.0 | 11434.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | instrumentos_cobertos | 4200.0 | 4200.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | mediana_duracao | 7.0 | 8.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | p90 | 54.0 | 56.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | tempo_acumulado | 68582.0 | 67936.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | ambiguidades | 7327.0 | 7327.0 | alternatives descriptive; no definitive selection |
| TEAE-PT | casos_sem_saida | 4.0 | 4.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | episodios_identificados | 13575.0 | 11171.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | instrumentos_cobertos | 3894.0 | 3894.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | mediana_duracao | 7.0 | 35.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | p90 | 365.0 | 807.0000000000002 | alternatives descriptive; no definitive selection |
| TEAE-PC | tempo_acumulado | 468903.0 | 403097.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | ambiguidades | 6387.0 | 6387.0 | alternatives descriptive; no definitive selection |
| TEAE-PC | casos_sem_saida | 339.0 | 339.0 | alternatives descriptive; no definitive selection |

## Assinatura, recorrência e censura

A posição temporal usa a união qualificada das tabelas 5N. Episódios no mesmo dia da assinatura permanecem indeterminados quando a ordem não é demonstrável. A ausência de saída foi mantida separada de censura potencial; nenhuma censura foi declarada defensável automaticamente. A recorrência distingue múltiplos episódios de registros repetidos.

## Parecer de viabilidade

| indicator | dimension | classification | evidence |
| --- | --- | --- | --- |
| TEAE-P | viabilidade_de_calculo_descritivo | V2 — calculável com restrições | 2897 episódios D2 completos; ambiguidades e saídas ausentes separadas |
| TEAE-P | relevancia_operacional_preliminar | V2 — calculável com restrições | orientação Innovatis inicial; estados e fases ainda não validados individualmente |
| TEAE-P | futuro_alvo_machine_learning | V3 — não defensável | sem data de contratação Innovatis, PIT completo e censura defensável; nenhum modelo treinado |
| TEAE-PT | viabilidade_de_calculo_descritivo | V2 — calculável com restrições | 2836 episódios D2 completos; ambiguidades e saídas ausentes separadas |
| TEAE-PT | relevancia_operacional_preliminar | V2 — calculável com restrições | orientação Innovatis inicial; estados e fases ainda não validados individualmente |
| TEAE-PT | futuro_alvo_machine_learning | V3 — não defensável | sem data de contratação Innovatis, PIT completo e censura defensável; nenhum modelo treinado |
| TEAE-PC | viabilidade_de_calculo_descritivo | V2 — calculável com restrições | 1609 episódios D2 completos; ambiguidades e saídas ausentes separadas |
| TEAE-PC | relevancia_operacional_preliminar | V2 — calculável com restrições | orientação Innovatis inicial; estados e fases ainda não validados individualmente |
| TEAE-PC | futuro_alvo_machine_learning | V3 — não defensável | sem data de contratação Innovatis, PIT completo e censura defensável; nenhum modelo treinado |
| TEAE consolidado | viabilidade_de_calculo_descritivo | V3 — não defensável | combina fases operacionalmente distintas sem regra validada ou pesos autorizados |
| TEAE consolidado | relevancia_operacional_preliminar | V3 — não defensável | somatório entre proposta, plano e prestação perde interpretação comum |
| TEAE consolidado | futuro_alvo_machine_learning | V3 — não defensável | não há justificativa temporal/operacional para um alvo único |

TEAE-P, TEAE-PT e TEAE-PC são **calculáveis com restrições para descrição histórica**, mas a relevância operacional ainda depende de validação individual dos estados. Como futuro alvo supervisionado, os três permanecem **V3 — não defensáveis nesta etapa**, pela ausência da data de contratação da Innovatis, limitações PIT, ambiguidades e censura não demonstrada. Um TEAE consolidado também é V3: somar fases distintas perderia significado e não há pesos autorizados.

## Aplicabilidade futura ao Machine Learning

Os dados permitem investigação futura como alvo somente após nova validação temporal independente, definição do marco de previsão e decisão da Innovatis sobre a semântica operacional. Nesta etapa, a utilidade está limitada à descrição histórica condicionada. Nenhum modelo foi treinado.

## Limitações

- Presença de estado não equivale a duração válida.
- D1 pode fragmentar uma espera operacionalmente contínua; D2 pode combinar estados cuja equivalência ainda não foi validada.
- Empates intradiários impedem ordem confiável.
- Instrumentos sem evento ou sem saída não são tratados como ausência de espera nem como censura válida.
- A assinatura pública não coincide necessariamente com a contratação da Innovatis.
- Diferenças municipais e de modalidade são descritivas, não causais.

## Integridade

Treinamento: não executado. Novas coletas: não realizadas. Dependências: não instaladas. Operações Git: não executadas. Pacotes anteriores: preservados.
