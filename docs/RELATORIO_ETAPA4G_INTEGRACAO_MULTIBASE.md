# Etapa 4G — diagnóstico de integração multibase

## Resposta 1 — TSE

Foram encontrados somente `data/reference/tse_eleitoral/esquemas_tse.json`, `evidencias_posse.csv` e `situacao_totalizacao.json`. Não há tabela eleitoral municipal completa com resultados, cargo, eleito e data de divulgação associável aos 5.359 instrumentos.

Variáveis candidatas: ano/mandato, primeiro e último ano de mandato, alternância, continuidade e proximidade eleitoral. Variáveis comprovadamente elegíveis: 0. Instrumentos cobertos: 0/5.359 (0%), em todas as partições e 0 municípios. A existência das referências não comprova disponibilidade dos resultados. Conclusão: BLOQUEADO até obtenção de arquivos oficiais completos e versionados.

## Resposta 2 — Transferegov

O snapshot 4C contém campos adicionais. `valor_global_assinatura` é o único novo preditor A: está explicitamente associado ao valor original na assinatura e cobre 5.359/5.359 instrumentos. `valor_repasse`, `valor_contrapartida` e `orgao` têm cobertura física, mas não comprovação independente de que a versão disponível reproduz o cadastro no instante da assinatura; permanecem B/sensibilidade. `orgao_superior`, `origem_emenda` e flags de emenda não foram promovidos.

Os seis preditores 4E permanecem A. Não foram calculadas taxas novas usando o próprio instrumento. Conclusão: INTEGRÁVEL, com um novo preditor A e demais campos apenas parciais.

## Resposta 3 — PNCP

Não foi localizado artefato PNCP persistido no repositório. Logo, instrumentos cobertos: 0/5.359 (0%), municípios: 0, treino/validação/teste: 0. Não foram criadas variáveis nem zeros para representar ausência de cobertura. Conclusão: BLOQUEADO localmente; seria necessária coleta oficial versionada com data de publicação, órgão e identificador.

## Resposta 4 — CAPAG

As 16 publicações catalogadas foram preservadas no namespace fiscal com hashes. Na matriz 4C, a CAPAG elegível cobre 720 instrumentos, todos nas coortes 2018 (399) e 2019 (321). A ausência ocorre em 2008–2017 (3.892 instrumentos), 2020 (284), 2021 (739), 2022 (239) e 2023 (386). O diagnóstico não encontrou ganho adicional no subconjunto point-in-time.

As causas operacionais combinadas são publicação/corte temporal incompatível com a data de previsão ou ausência de correspondência no subconjunto CAPAG temporal. Não foi atribuída publicação posterior. Conclusão: PARCIAL; a recuperação adicional não é demonstrável com os recursos já coletados.

## Resposta 5 — Integração

Todos os cenários usam left join e preservam 5.359 linhas:

| Cenário | Variáveis A | Instrumentos preservados | Informação válida | Treino | Validação | Teste |
|---|---:|---:|---:|---:|---:|---:|
| Transferegov atual | 6 | 5.359 | 5.359 | 3.711 | 1.023 | 625 |
| Transferegov ampliado | 7 | 5.359 | 5.359 | 3.711 | 1.023 | 625 |
| + TSE | 6 | 5.359 | 0 | 0 | 0 | 0 |
| + PNCP | 6 | 5.359 | 0 | 0 | 0 | 0 |
| + CAPAG | 6 | 5.359 | 720 | 720 | 0 | 0 |
| Multibase elegível | 7 | 5.359 | 5.359 para Transferegov; CAPAG parcial | 3.711 | 1.023 | 625 |

A estratégia recomendada é Transferegov atual + `valor_global_assinatura`; CAPAG permanece bloco de sensibilidade separado. Não houve seleção por desempenho.

## Resposta 6 — Preditores

Preditores iniciais: 6. Novo preditor A: 1 (`valor_global_assinatura`). Total A: 7. Preditores B: 4 campos adicionais avaliados, incluindo CAPAG e valores/campo administrativo sem snapshot independente. Preditores bloqueados: TSE e PNCP, além de campos futuros ou sem proveniência temporal.

A cobertura dos sete A é 100% nas três partições para a população atual. A cobertura CAPAG é 19,4% no treino e 0% na validação/teste. Municípios representados: 223 na matriz principal.

## Prevalência

Os rótulos permanecem inalterados: treino 2.840/3.711 (76,5%), validação 955/1.023 (93,4%) e teste 520/625 (83,2%). A diferença é temporal/composicional e deve ser tratada pela equipe na avaliação e calibração; não foi usada para alterar Y ou selecionar variáveis.

## Artefatos e verificação

Os resultados estão em `dados/analitico/integracao_multibase/versoes/4g1c7e9a2b5d0f3e6a8c/`, com inventários, cobertura por partição, diagnóstico CAPAG, cenários, matriz candidata, manifesto e checksums. Os testes direcionados 4G passaram 2/2; joins preservaram 5.359 instrumentos, sem duplicidade e sem colunas futuras nos preditores. Nenhum modelo foi treinado e os pacotes 4D/4E não foram modificados.
