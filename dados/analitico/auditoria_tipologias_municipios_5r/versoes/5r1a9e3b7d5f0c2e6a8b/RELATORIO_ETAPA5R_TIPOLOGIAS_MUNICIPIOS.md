# RELATÓRIO ETAPA 5R — TIPOLOGIAS E MUNICÍPIOS

## Populações e fontes

- Instrumentos originais: **5601**.
- Instrumentos modelados 5P: **4242**.
- Universo efetivo auditado da 5Q: **4242**, conforme seleção congelada da 5P/5Q.
- Municípios: **223**.
- Modalidades originais: CONTRATO DE REPASSE, CONVENIO, TERMO DE COMPROMISSO.

## Modalidades e durações

| modalidade | codigo_modalidade | descricao | n_original | n_transicao_valida | n_sem_evento_observado | n_elegivel_5p | n_treino | n_validacao | n_teste | n_municipios |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CONTRATO DE REPASSE | não disponível | CONTRATO DE REPASSE | 3778 | 3465 | 313 | 3242 | 2093 | 694 | 455 | 223 |
| CONVENIO | não disponível | CONVENIO | 1709 | 1128 | 581 | 1000 | 607 | 253 | 140 | 223 |
| TERMO DE COMPROMISSO | não disponível | TERMO DE COMPROMISSO | 114 | 113 | 1 | 0 | 0 | 0 | 0 | 71 |

Resumo das durações elegíveis: CONTRATO DE REPASSE: mediana 527.0 dias (n=3242); CONVENIO: mediana 532.5 dias (n=1000).

`tipo_instrumento` não existe como campo independente nos artefatos consultados; foi tratado como alias conceitual de `modalidade` e não duplicado.

## Tipologias de projeto

Não foram localizados campos textuais explícitos de objeto, finalidade, programa ou área temática. Portanto, os **5601** instrumentos foram classificados como **T9 — Indeterminado**, com necessidade de revisão humana. Nenhuma categoria T1–T8 foi inventada.

## Modalidade no modelo 5Q

O modelo auditado é `S4_RandomForest_log1p`, com MAE de validação 171,303 e teste reutilizado 227,914 dias. A importância por permutação disponível para modalidade foi: modalidade: 0.001304. A medida é específica do modelo, da partição e da métrica; não é causal nem demonstra irrelevância.

## Municípios e histórico

Os perfis municipais, combinações município–modalidade–T9 e faixas de densidade estão nos CSVs correspondentes. O histórico anterior foi calculado apenas para instrumentos com assinatura estritamente anterior e transição ocorrida antes da assinatura atual. Isso demonstra ordem temporal por ocorrência, não disponibilidade PIT comprovada.

## Variáveis contratuais

`concedente`, `valor_global_assinatura` e `data_fim_vigencia_original` têm cobertura observada, mas permanecem PIT-B: não há snapshot histórico independente suficiente para provar que o valor utilizado estava disponível na assinatura. Valores posteriores e vigências prorrogadas não foram convertidos em originais.

## Gates e decisão

| gate | status | evidence | limitation |
| --- | --- | --- | --- |
| R1 | PARCIAL | 3 modalidades inventariadas; 2 atingem pelo menos 30 instrumentos elegíveis 5P. | A cobertura de modalidades sem suporte não sustenta comparação equivalente. |
| R2 | FAIL | 0 instrumentos receberam T1-T8 de regras explícitas; 5601 permanecem T9. | T9 domina quando não há objeto textual; revisão humana continua necessária. |
| R3 | PARCIAL | 223 municípios; fração com pelo menos cinco elegíveis=1.000; razão máximo/mínimo=17.0. | Concentração municipal impede estimativas independentes uniformes. |
| R4 | PARCIAL | IDs de validação/teste 5Q reconciliados com 5P; disponibilidade PIT de históricos e contratos não foi comprovada. | Ordem temporal por ocorrência não equivale a snapshot PIT. |
| R5 | PARCIAL | Integridade das fontes=aprovada; comparações descritivas são possíveis quando há suporte. | Segmentação preditiva permanece condicionada a tipologia e PIT. |

**DECISÃO FINAL:** **Caminho B — segmentação descritiva/exploratória**. Há suporte para comparar município e modalidade após a contratação, mas não para usar tipologias ou histórico municipal como segmentação operacional PIT sem nova evidência.

**TREINAMENTO:** não executado.
**NOVAS DEPENDÊNCIAS:** nenhuma.
**OPERAÇÕES GIT:** nenhuma.
**PACOTES ANTERIORES:** preservados.

**PRÓXIMA AÇÃO:** qualificar fontes históricas de objeto/projeto e snapshots PIT antes de qualquer experimento segmentado.


## RESPOSTA OBRIGATORIA

**INSTRUMENTOS ORIGINAIS:** 5601.

**INSTRUMENTOS MODELADOS 5P/5Q:** 4242.

**MODALIDADES IDENTIFICADAS:** 3 — CONTRATO DE REPASSE, CONVENIO, TERMO DE COMPROMISSO.

**MODALIDADES COM AMOSTRA SUFICIENTE:** CONTRATO DE REPASSE, CONVENIO; critério: pelo menos 30 instrumentos elegíveis 5P.

**MODALIDADE E TIPO SAO REDUNDANTES?:** sim, no sentido de que `tipo_instrumento` não é campo independente; não foi duplicado.

**IMPORTANCIA DA MODALIDADE NO MODELO 5Q:** modalidade: 0.001304; permutação em MAE negativo, sem interpretação causal.

**CAMPOS DE OBJETO LOCALIZADOS:** nenhum.

**INSTRUMENTOS COM OBJETO IDENTIFICAVEL:** 0.

**TIPOLOGIAS IDENTIFICADAS:** T9: 5601.

**TIPOLOGIAS INDETERMINADAS:** 5601.

**TIPOLOGIAS PIT-A:** nenhuma.

**TIPOLOGIAS PIT-B/C/E:** T9 — Indeterminado (PIT-E); sem comprovação PIT.

**MUNICIPIOS:** 223; confirmado contra o universo original.

**MUNICIPIOS COM HISTORICO RELEVANTE:** 196; critério: pelo menos 10 instrumentos elegíveis 5P.

**MUNICIPIOS COM HISTORICO INSUFICIENTE:** 27; abaixo de 10 instrumentos elegíveis 5P.

**COBERTURA MUNICIPIO × MODALIDADE:** 517 combinações observadas no universo original; suporte 5P está separado no CSV.

**COBERTURA MUNICIPIO × TIPO:** 517 combinações, todas baseadas em T9 na ausência de objeto explícito.

**COBERTURA MUNICIPIO × MODALIDADE × TIPO:** 517 combinações auditadas.

**CONCEDENTE PIT-A:** não.

**VALOR ORIGINAL PIT-A:** parcial; cobertura observada, snapshot histórico não comprovado.

**VIGENCIA INICIAL PIT-A:** parcial; data original disponível em cobertura restrita, validade histórica não comprovada.

**VIABILIDADE M1:** descritiva/condicionada.

**VIABILIDADE M2:** insuficiente.

**VIABILIDADE M3:** insuficiente/condicionada.

**GATE R1:** PARCIAL.
**GATE R2:** FAIL.
**GATE R3:** PARCIAL.
**GATE R4:** PARCIAL.
**GATE R5:** PARCIAL.

**DECISAO FINAL:** Caminho B — segmentação descritiva/exploratória.

**PRINCIPAL LIMITACAO:** ausência de campos de objeto e ausência de prova PIT para históricos e variáveis contratuais.

**PROXIMA ACAO RECOMENDADA:** recuperar evidência histórica oficial de objeto/projeto e snapshots PIT antes de qualquer experimento segmentado.

**TREINAMENTO:** não executado.
**NOVAS DEPENDENCIAS:** nenhuma.
**OPERACOES GIT:** nenhuma.
**PACOTES ANTERIORES:** preservados.
