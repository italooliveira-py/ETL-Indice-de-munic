# Etapa 4M — Auditoria da cobertura e consistência multibase

## A. Integridade

As matrizes de referência, S1, S2 e S3 possuem 5.359 linhas, 223 municípios, IDs únicos, zero IDs nulos, zero duplicidades, zero alvos nulos e partições 3.711/1.023/625. As três matrizes experimentais têm 25 colunas; a referência tem 13.

O alvo e os campos Transferegov da referência permanecem idênticos entre os cenários. Não foram detectados preenchimentos artificiais com zero nos campos complementares. Os hashes das fontes auditadas estão em `manifesto.json` e `checksums.sha256`.

## B. Cobertura por partição

| Cenário | Partição | Total | SICONFI | CAPAG | Ambas | Qualquer | % |
|---|---|---:|---:|---:|---:|---:|---:|
| S1 | treino | 3.711 | 0 | 720 | 0 | 720 | 19,40 |
| S1 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 | 100,00 |
| S1 | teste | 625 | 625 | 625 | 625 | 625 | 100,00 |
| S2 | treino | 3.711 | 0 | 647 | 0 | 647 | 17,43 |
| S2 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 | 100,00 |
| S2 | teste | 625 | 625 | 625 | 625 | 625 | 100,00 |
| S3 | treino | 3.711 | 0 | 349 | 0 | 349 | 9,40 |
| S3 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 | 100,00 |
| S3 | teste | 625 | 625 | 625 | 625 | 625 | 100,00 |

A cobertura não é representativa da população completa: o treino histórico anterior a 2020 não possui SICONFI e tem CAPAG parcial.

## C. Cobertura anual

Entre 2008 e 2017, a cobertura complementar é zero. Em 2018 começa a CAPAG: 399 instrumentos em S1, 326 em S2 e 28 em S3. Em 2019 e 2020 a CAPAG cobre todos os instrumentos das respectivas coortes. O SICONFI começa em 2021, com 739 instrumentos, e cobre todos os instrumentos de 2022 e 2023.

As tabelas completas estão em `cobertura_por_ano.csv`. A queda S1→S3 em 2018 e a ausência anterior refletem o calendário proxy e a cobertura das fontes, não permitem concluir indisponibilidade oficial histórica.

## D. Cobertura municipal

Os 223 municípios aparecem na população. A cobertura municipal detalhada está em `cobertura_por_municipio.csv`; a concentração não deve ser interpretada como qualidade administrativa. Em S1, 204 municípios têm algum complementar no treino; em S3, 164. Na validação, 217 municípios têm cobertura em todos os cenários; no teste, 196.

## E. Investigação SICONFI constante

Os 1.364 instrumentos SICONFI são os mesmos nos três cenários porque todos os registros fiscais elegíveis ficam suficientemente antes da assinatura para os três lags DCA (120, 123 e 150 dias). Não há filtro explícito por CAPAG no módulo de seleção.

O comportamento é legítimo no nível de cobertura de instrumentos, mas não significa valores idênticos: S1/S2 não mudam células fiscais; S2/S3 mudam 141 células fiscais. Portanto, a sensibilidade ocorre no valor/período selecionado, não na presença do instrumento.

## F. Dependência SICONFI/CAPAG

Em cada cenário: apenas SICONFI = 0; apenas CAPAG = 1.004 (S1), 931 (S2), 633 (S3); ambas = 1.364. A contenção resulta dos calendários: SICONFI só alcança instrumentos de 2021–2023, coortes para as quais a CAPAG proxy também está disponível. A seleção foi executada separadamente e não há evidência de junção interna ou uso de CAPAG como tabela-base. A dependência é explicável pelos períodos, embora reduza a capacidade de separar os efeitos das fontes.

## G. Diferenças S1/S2/S3

- S1→S2: 73 instrumentos deixam de ter CAPAG; nenhum entra; 57 células CAPAG mudam; nenhuma célula SICONFI muda.
- S2→S3: 298 deixam de ter CAPAG; 141 células SICONFI e 1.656 células CAPAG mudam.
- S1→S3: 371 deixam de ter CAPAG; 141 células SICONFI e 1.713 células CAPAG mudam.

A monotonicidade da cobertura é respeitada: S1 ≥ S2 ≥ S3. A mudança de valor sem mudança de cobertura confirma que os cenários não são apenas máscaras de presença.

## H. Distribuição do alvo

A comparação é descritiva. No treino S1, a prevalência de Y=1 é 82,64% entre cobertos e 75,06% entre não cobertos; em S2, 81,61% contra 75,46%; em S3, 77,36% contra 76,44%. Validação e teste estão 100% cobertos, portanto não há grupo não coberto nessas partições. Isso evidencia possível viés de cobertura e impede comparar modelos na população completa sem ressalva.

## I. Qualidade dos valores

Os quatro campos SICONFI têm valores positivos e sem zeros/negativos em S1. Receita e despesa têm 1.364 valores; caixa tem 1.361; restos a pagar tem 1.115. Os componentes numéricos CAPAG `divida_consolidada_bruta` e `receita_corrente_liquida` estão nulos em todas as matrizes; não foram artificialmente preenchidos. As quatro classificações CAPAG têm valores categóricos preservados, com 4–6 categorias distintas.

## J. Risco temporal

O SICONFI é uma fotografia municipal-ano retrospectiva sem snapshot de versão; risco de revisão é possível e não quantificável. CAPAG possui recursos oficiais e revisões, mas os valores experimentais continuam proxy C. Nenhuma proxy elimina vazamento retrospectivo; os campos de auditoria ficam separados dos preditores.

## K. Avaliação metodológica

As matrizes permitem análise descritiva e sensibilidade S1/S2/S3. Comparação experimental na subamostra conjunta é possível, mas a cobertura é concentrada nos anos 2021–2023 e todo o teste está coberto. A comparação com a população completa e qualquer experimento preditivo são condicionados ao viés de seleção, às revisões retrospectivas e à ausência de SICONFI no treino antigo. Não foi realizado treinamento.

## L. Testes

- Integridade: aprovada por verificações alternativas.
- Cardinalidade, IDs, alvo e partições: aprovados.
- Monotonicidade: aprovada.
- Dependência e transições: calculadas.
- Qualidade e hashes: calculados.
- `pytest`: não disponível; suíte não declarada aprovada.
- E06: verificador aprovado, sem divergências.

Artefatos completos: `dados/analitico/auditoria_cobertura_multibase/versoes/4m1a7c9e3b5d0f2e6a8c/`.
