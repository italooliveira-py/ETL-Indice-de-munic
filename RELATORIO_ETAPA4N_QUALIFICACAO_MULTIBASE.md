# Etapa 4N — Diagnóstico da capacidade de aprendizado multibase

## Decisão

**DECISÃO DE VIABILIDADE: B — viável apenas em subamostra.**

O SICONFI tem zero observações no treinamento completo de 3.711 instrumentos. CAPAG possui cobertura e as duas classes no treino, mas somente em subamostras: 720 instrumentos em S1, 647 em S2 e 349 em S3. Portanto, não há suporte para um experimento fiscal multibase na população completa, mas existe suporte condicionado para comparar Transferegov + CAPAG em subamostras temporais.

## A. Diagnóstico quantitativo

Cobertura individual no treino:

- SICONFI: 0% para receita, despesa, caixa e restos a pagar em S1/S2/S3.
- CAPAG categórica: 19,40% em S1, 17,43% em S2 e 9,40% em S3.
- CAPAG dívida consolidada bruta e receita corrente líquida: 0% em todas as partições; inteiramente nulas.

Na validação e no teste há cobertura complementar, mas isso não compensa a ausência no treinamento. As tabelas completas estão em `diagnostico_variaveis.csv`, `cobertura_treinamento.csv` e `cobertura_por_ano.csv`.

## B. Coortes e classes

No treinamento, a CAPAG começa em 2018 e concentra-se em 2018–2019. Não há cobertura complementar entre 2008 e 2017.

| Cenário | Subamostra CAPAG | Y=1 | Y=0 | Municípios |
|---|---:|---:|---:|---:|
| S1 | 720 | 595 | 125 | 204 |
| S2 | 647 | 528 | 119 | 196 |
| S3 | 349 | 270 | 79 | 164 |

As duas classes estão presentes nas três subamostras, mas há concentração temporal e risco de seleção. Todas as 223 unidades municipais aparecem na população; não há municípios exclusivos do teste, embora a cobertura complementar no teste esteja concentrada em 196 municípios.

## C. Variação e redundância

As quatro classificações CAPAG têm variação categórica no treino, com 4–5 valores distintos por cenário. Os dois componentes numéricos CAPAG são nulos e foram excluídos dos contratos utilizáveis.

Os campos SICONFI têm valores reais nas matrizes, mas zero suporte no treino; são apenas descritivos para o benchmark completo e podem ser usados somente em diagnósticos/subamostras pós-2020, não como preditores treináveis no corte completo.

## D. Comparabilidade temporal

O treino cobre 2008–2019, a validação 2020–2021 e o teste 2022–2023. A cobertura fiscal complementar cresce abruptamente nas coortes recentes: validação e teste são integralmente cobertos, enquanto o treino antigo não é.

Isso cria deslocamento estrutural entre treino e avaliação. As estatísticas por partição estão em `comparabilidade_temporal.csv`; elas são diagnósticas, não métricas de capacidade preditiva.

## E. Proxies

S1, S2 e S3 são nível C e não PIT comprovado. A sensibilidade modifica CAPAG e alguns valores SICONFI, mas não corrige a ausência de SICONFI no treino. S1 é o cenário recomendado para a subamostra CAPAG, com S2/S3 como sensibilidades, sem escolher por associação com Y.

## F. Trilha B executada

Foram criados contratos somente com IDs, partições e referências às matrizes 4L:

- B1: Transferegov completo.
- B2: Transferegov + SICONFI; contrato documental, sem suporte de treino.
- B3: Transferegov + CAPAG por S1/S2/S3; subamostras com duas classes.
- B4: Transferegov + SICONFI + CAPAG; treino conjunto vazio, portanto não modelável.

As matrizes grandes não foram duplicadas. Os contratos estão em `contratos_modelagem.json` e `data/ids/`.

## G. Protocolo futuro

- E0: Transferegov completo.
- E1/E2/E3: Transferegov + CAPAG S1/S2/S3 nos mesmos IDs de cada contrato B3.
- E4: conjunto SICONFI+CAPAG apenas como diagnóstico, pois o treino conjunto é vazio.

Qualquer pré-processamento futuro deve ser ajustado somente no treino de cada contrato. Nenhum modelo foi treinado nesta etapa.

## H. Limitações

- Disponibilidade fiscal presumida e concentrada em períodos recentes.
- Risco de revisão retrospectiva não eliminado.
- SICONFI sem suporte no treino completo.
- CAPAG numérica incompleta.
- Comparação na população completa confundiria efeito de preditor com efeito de seleção.

## Testes

- Diagnóstico de cobertura, classes, cardinalidade e municípios: executado por verificações alternativas.
- Contratos B1–B4: gerados com IDs únicos e partições preservadas.
- E06: verificador aprovado, sem alterações.
- `pytest`: indisponível; suíte não declarada aprovada.
- Treinamento: não executado.
