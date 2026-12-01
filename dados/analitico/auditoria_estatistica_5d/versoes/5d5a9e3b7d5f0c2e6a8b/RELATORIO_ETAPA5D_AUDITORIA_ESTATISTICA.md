# Relatório Etapa 5D — Auditoria estatística e elegibilidade temporal

## Escopo e método

Foram auditadas as 16 matrizes M0–M7 da Etapa 5C sobre a população congelada do E06. A análise foi descritiva, sem treinamento, ajuste de hiperparâmetros, seleção supervisionada ou novas coletas. As fontes anteriores foram lidas somente para inventário, cobertura, hashes e contratos temporais.

## Status por experimento

| Contrato | Evidência | Decisão | Justificativa |
|---|---|---|---|
| M0 | A | APTO PARA PROTOCOLO FUTURO | referência E06 |
| M1 | B/C | APTO CONDICIONADO | condicionado a disponibilidade temporal |
| M2 | B | APTO CONDICIONADO | condicionado a disponibilidade temporal |
| M3 | B/D | EXPLORATÓRIO | descritivo/sensibilidade; evidência D presente |
| M4 | B/D | EXPLORATÓRIO | descritivo/sensibilidade; evidência D presente |
| M5 | B/C | APTO CONDICIONADO | condicionado a disponibilidade temporal |
| M6 | B/D | EXPLORATÓRIO | descritivo/sensibilidade; evidência D presente |
| M7 | B/D | EXPLORATÓRIO | descritivo/sensibilidade; evidência D presente |

## Tabela obrigatória de comparações

| Comparação | População comum | Treino | Validação | Teste | Evidência temporal | Decisão | Justificativa |
|---|---:|---:|---:|---:|---|---|---|
| C1 | 5359 | 3711 | 1023 | 625 | B/C | APTO CONDICIONADO | IDs pareados; limitações temporais documentadas |
| C2 | 5359 | 3711 | 1023 | 625 | B | APTO CONDICIONADO | IDs pareados; limitações temporais documentadas |
| C3 | 5359 | 3711 | 1023 | 625 | B/D | EXPLORATÓRIO | IDs pareados; limitações temporais documentadas |
| C4 | 5359 | 3711 | 1023 | 625 | B/D | EXPLORATÓRIO | IDs pareados; limitações temporais documentadas |
| C5 | 5359 | 3711 | 1023 | 625 | B/C | APTO CONDICIONADO | IDs pareados; limitações temporais documentadas |
| C6 | 5359 | 3711 | 1023 | 625 | B/D | EXPLORATÓRIO | IDs pareados; limitações temporais documentadas |
| C7 | 5359 | 3711 | 1023 | 625 | B/D | EXPLORATÓRIO | IDs pareados; limitações temporais documentadas |
| C8 | 5359 | 3711 | 1023 | 625 | B/D | EXPLORATÓRIO | IDs pareados; limitações temporais documentadas |

## Resultado final obrigatório

**MATRIZES 5C IDENTIFICADAS:** 16.

**MATRIZES ÍNTEGRAS:** 16, com hashes registrados em `inventario_matrizes_5c.csv`.

**E06 PRESERVADO:** sim.

**4V PRESERVADO:** sim.

**5A PRESERVADO:** sim.

**5B.1 PRESERVADO:** sim.

**COBERTURA ESTRUTURAL:** 5.359 instrumentos no M0; partições 3.711/1.023/625.

**COBERTURA FISCAL EFETIVA:** M3/S1: algum=1574, cinco=273; M3/S2: algum=1574, cinco=273; M3/S3: algum=1554, cinco=273; M4/S1: algum=1576, cinco=273; M4/S2: algum=1576, cinco=273; M4/S3: algum=1556, cinco=273; M6/S1: algum=3711, cinco=272; M6/S2: algum=3711, cinco=272; M6/S3: algum=3711, cinco=272; M7/S1: algum=3711, cinco=272; M7/S2: algum=3711, cinco=272; M7/S3: algum=3711, cinco=272.

**COBERTURA TSE EFETIVA:** as 14 variáveis estão inventariadas por split em `cobertura_por_variavel.csv`; T0 tem evidência B/C e T1 evidência B.

**CASOS COMPLETOS:** M0/NA: treino=3711; M1/NA: treino=3632; M2/NA: treino=720; M5/NA: treino=711; M3/S1: treino=273; M3/S2: treino=273; M3/S3: treino=273; M4/S1: treino=273; M4/S2: treino=273; M4/S3: treino=273; M6/S1: treino=272; M6/S2: treino=272; M6/S3: treino=272; M7/S1: treino=272; M7/S2: treino=272; M7/S3: treino=272.

**M0–M7:** M0 apto para protocolo futuro; M1, M2 e M5 aptos condicionados; M3, M4, M6 e M7 exploratórios.

**COMPARAÇÕES C1–C8:** C1, C2 e C5 condicionadas; C3, C4, C6, C7 e C8 exploratórias.

**POPULAÇÕES COMUNS:** preparadas para C1–C8, com 5.359 IDs comuns e hashes preservados.

**CLASSES DISPONÍVEIS:** treino com 2.840 casos y=1 e 871 y=0; suporte por população está em `suporte_classes_populacoes.csv`.

**MATURIDADE HISTÓRICA DOS RÓTULOS:** não verificável historicamente; maturidade lógica de 365 dias não substitui snapshot point-in-time.

**PROTOCOLOS V1–V4:** condicionados; V1 é referência E06, V2 depende de auditoria do corte, V3 fiscal permanece exploratório e V4 é sensibilidade S1/S2/S3.

**VARIÁVEIS TSE COM VARIABILIDADE:** tse_ano_mandato, tse_ano_eleicao_municipal, tse_dias_desde_ultima_eleicao, tse_dias_ate_proxima_eleicao_ordinaria_prevista, tse_janela_pre_eleitoral, tse_janela_pos_eleitoral, tse_data_eleicao_anterior, tse_data_proxima_eleicao_prevista, tse_alternancia_eleitoral, tse_continuidade_eleito, tse_reeleicao_eleito, tse_margem_votos_eleicao_anterior, tse_quantidade_candidaturas_prefeito.

**VARIÁVEIS FISCAIS COM VARIABILIDADE:** proxy_capag_classificacao, proxy_endividamento_classificacao, proxy_poupanca_corrente_classificacao, proxy_liquidez_classificacao, receita_corrente_bruta_realizada, despesa_corrente_liquidada, caixa_equivalentes, restos_pagar_processados_inscritos, restos_pagar_nao_processados_inscritos.

**VARIÁVEIS REDUNDANTES:** pares e tamanhos de interseção estão em `diagnostico_redundancia.csv`; nenhum par foi removido por seleção supervisionada.

**VARIÁVEIS TEMPORALMENTE BLOQUEADAS:** as cinco SICONFI em M3, M4, M6 e M7, por evidência D; proxies CAPAG/TSE continuam condicionadas por evidência parcial.

**RISCO DE VAZAMENTO:** identificado como risco temporal nos contratos com D; não há conclusão preditiva nesta etapa.

## Limitações e continuidade

CAPAG, TSE e SICONFI preservam suas ausências e não foram convertidos em zeros. F1–F3 não são apresentados como historicamente comprovados. A Etapa 5E somente poderá ser autorizada após revisão deste pacote e confirmação dos critérios em `CRITERIOS_AUTORIZACAO_MODELAGEM.md`.
