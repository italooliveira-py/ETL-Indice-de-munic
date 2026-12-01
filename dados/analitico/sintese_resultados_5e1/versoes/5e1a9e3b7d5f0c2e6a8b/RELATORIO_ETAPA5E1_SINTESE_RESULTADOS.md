# Relatório Etapa 5E.1 — Síntese crítica dos resultados

## Escopo e fonte

Esta auditoria é somente de leitura e usa exclusivamente `experimentos_multibase_5e/versoes/5e1b9e3b7d5f0c2e6a8b`. A versão intermediária `5e1a...` não foi usada. Nenhum modelo foi treinado, ajustado ou selecionado.

O pacote registra 5.359 instrumentos, 223 municípios, 3.711 observações de treino, 1.023 de validação, 625 de teste e 242 censuradas. O protocolo congelado foi verificado pelo SHA-256 `edd261dc33b4044a70db15b712f0356353e3b875a47a7bf5caebe3012fa518c7`.

## A. Experimentos E1–E6

| Experimento | População | Classificação | Teste ROC delta médio | Teste PR delta médio | Teste Brier direcional médio | Validação ROC delta médio | Validação PR delta médio | Validação Brier direcional médio |
|---|---|---|---:|---:|---:|---:|---:|---:|
| E1 | P1 | Ganho inconclusivo | +0.0345 | +0.0219 | -0.0545 | -0.0184 | -0.0033 | -0.0604 |
| E2 | P1 | Ganho inconclusivo | +0.0019 | +0.0035 | +0.0043 | -0.0196 | -0.0047 | +0.0024 |
| E3 | P1 | Ganho inconclusivo | +0.0339 | +0.0179 | -0.0563 | -0.0161 | -0.0040 | -0.0621 |
| E4 | P2 | Piora observada | -0.0186 | -0.0062 | +0.0048 | +0.0244 | +0.0053 | +0.0084 |
| E5_C5a | P1 | Ganho inconclusivo | -0.0098 | -0.0023 | -0.0099 | +0.0059 | +0.0013 | -0.0116 |
| E6_C5b | P2 | Ganho inconclusivo | +0.0170 | +0.0026 | +0.3306 | -0.0164 | -0.0049 | +0.3289 |

Os deltas de ROC-AUC e PR-AUC são complementar menos baseline. Para Brier, o delta direcional é baseline menos complementar, de modo que valor positivo representa menor Brier no complemento. A tabela CSV também preserva o delta bruto publicado, complementar menos baseline.

### Interpretação individual

- **E1: Ganho inconclusivo.** Discriminação média positiva (+0.0345; +0.0219), mas calibração/Brier piorou (-0.0545).
- **E2: Ganho inconclusivo.** Os resultados são mistos entre algoritmos, partições ou métricas (teste médio ROC +0.0019, PR +0.0035, Brier direcional +0.0043).
- **E3: Ganho inconclusivo.** Discriminação média positiva (+0.0339; +0.0179), mas calibração/Brier piorou (-0.0563).
- **E4: Piora observada.** No teste, ROC-AUC e PR-AUC médios foram negativos (-0.0186; -0.0062); Brier direcional médio +0.0048.
- **E5_C5a: Ganho inconclusivo.** Os resultados são mistos entre algoritmos, partições ou métricas (teste médio ROC -0.0098, PR -0.0023, Brier direcional -0.0099).
- **E6_C5b: Ganho inconclusivo.** Os resultados são mistos entre algoritmos, partições ou métricas (teste médio ROC +0.0170, PR +0.0026, Brier direcional +0.3306).

Nenhum experimento satisfaz simultaneamente ganho de discriminação e calibração de forma consistente nos dois algoritmos, nas duas sementes e nas duas partições. Portanto, não há seleção de modelo para produção.

## B. SICONFI — sensibilidade retrospectiva

S1, S2 e S3 foram mantidos em uma trilha separada, com população P3, e não constituem evidência point-in-time. A ausência de comprovação PIT impede promover qualquer resultado SICONFI ao conjunto principal.

| Cenário | Teste ROC delta médio | Teste PR delta médio | Teste Brier direcional médio |
|---|---:|---:|---:|
| S1 | -0.0551 | -0.0152 | -0.0674 |
| S2 | -0.0551 | -0.0152 | -0.0674 |
| S3 | -0.0551 | -0.0152 | -0.0674 |

Os números acima são descritivos e foram calculados somente dentro das previsões existentes. A sensibilidade não foi usada para escolher variáveis, algoritmo, hiperparâmetros ou população.

## C. Comparação com E06

Foi reproduzida a população e a separação temporal registradas no pacote E06: 5.359 instrumentos, 3.711/1.023/625 por partição, 242 censurados separados e os sete preditores Transferegov no núcleo M0. E1–E3 e C5a usam P1; E4 e C5b usam P2, cujo treino tem 720 instrumentos, enquanto validação e teste permanecem com 1.023 e 625.

O que mudou é a população analítica quando CAPAG está disponível e a adição incremental de TSE ou CAPAG. Portanto, métricas de E1–E6 não são automaticamente comparáveis a qualquer métrica externa de E06 sem confirmar população, algoritmo, split, alvo e regra de avaliação. O teste 2022–2023 foi reutilizado e não é independente.

## D. Análise intramodalidade

As modalidades observadas foram `CONTRATO DE REPASSE` e `CONVENIO`. Ambas têm as duas classes nas partições avaliadas: no teste, n=472 (418/54) e n=153 (102/51); na validação, n=725 (668/57) e n=298 (287/11), respectivamente. A avaliação foi pareada por modalidade, algoritmo e semente; não foram feitas extrapolações para grupos pequenos.

| Split | Modalidade | n mínimo | y1 mínimo | y0 mínimo | Delta ROC médio | Delta PR médio | Delta Brier direcional médio |
|---|---|---:|---:|---:|---:|---:|---:|
| test | CONTRATO DE REPASSE | 472 | 418 | 54 | +0.0254 | +0.0090 | +0.0450 |
| test | CONVENIO | 153 | 102 | 51 | -0.0451 | -0.0305 | +0.0104 |
| validation | CONTRATO DE REPASSE | 725 | 668 | 57 | -0.0134 | -0.0030 | +0.0355 |
| validation | CONVENIO | 298 | 287 | 11 | +0.0037 | +0.0013 | +0.0313 |

## E. Síntese científica

E1, E2, E3, E5/C5a e E6/C5b são **ganhos inconclusivos**: há combinações com melhora em uma métrica e piora em outra, ou divergência entre algoritmos e partições. E4 é classificado como **piora observada na discriminação do teste**, pois os deltas médios de ROC-AUC e PR-AUC foram negativos nos dois algoritmos, embora o Brier tenha comportamento misto.

Não há **ganho incremental consistente**. Também não há base para inferência causal ou para transformar qualquer resultado em modelo produtivo.

## F. Limitações

- A cobertura fiscal e a validade histórica PIT permanecem condicionadas; SICONFI é não-PIT.
- As populações P1, P2 e P3 não são equivalentes; CAPAG reduz a população de treino em P2.
- Há dependência por município; os intervalos existentes usam bootstrap agrupado por `codigo_ibge`, com 100 repetições.
- O teste E06 2022–2023 foi reutilizado e não é independente.
- A validação tem apenas 68 negativos, embora o suporte seja suficiente para os cálculos realizados.
- Os resultados de modalidades são descritivos e não substituem validação temporal independente.
- O protocolo especifica Brier Skill, mas os CSVs publicados não o registram explicitamente; esta auditoria o reconstrói contra B0 a partir das previsões. O nome da coluna de delta é genérico, porém os valores de Brier seguem a direção declarada no protocolo (`baseline - complementary`); a forma bruta e a forma direcional foram preservadas aqui.

## G. Recomendação

Encerrar a rodada atual sem seleção de modelo e avançar somente para **nova validação temporal independente**, com protocolo previamente congelado e sem reutilizar 2022–2023 para decisão. A consolidação acadêmica pode descrever os resultados como evidência exploratória condicionada, mas não como desempenho prospectivo validado.

## Verificações de integridade

- IDs baseline/complementar: igualdade verificada por experimento, algoritmo, semente e partição.
- Métricas: ROC-AUC, PR-AUC e Brier reproduzidos diretamente das previsões.
- Brier Skill: reconstruído apenas porque não estava explicitamente publicado.
- Sementes: estabilidade calculada com média, desvio, mínimo e máximo.
- Intervalos: somente os 100-bootstrap existentes foram usados; nenhum intervalo novo foi inventado.
- Teste: o manifesto registra `test_selection_used=false`, mas `test_reused=true`.
- Operações proibidas: nenhum treinamento, ajuste, coleta, instalação de dependência ou operação Git foi executado nesta auditoria.
