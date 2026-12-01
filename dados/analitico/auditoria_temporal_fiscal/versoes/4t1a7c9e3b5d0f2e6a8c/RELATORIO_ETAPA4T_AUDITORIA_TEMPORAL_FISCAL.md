# Relatório Etapa 4T — Auditoria temporal fiscal

## Resultado executivo

- Primeira homologação SICONFI: não recuperada nos artefatos locais; evidência parcial de interface oficial.
- Retificações: 8 registros locais com `status_relatorio=RE`, sem confirmação de evento de retificação.
- Valores fiscais históricos versionados: não recuperados.
- CAPAG: 16 recursos oficiais preservados; 2 catalogados como revisão.
- 4K: reproduzida a partir de `data_status - fim_periodo`; essa semântica não prova primeira publicação.
- Recalibração: não aplicada; T1/T2/T3 não são suportadas pela evidência recuperada.

## Resultados obrigatórios

- SICONFI primeira homologação: não recuperada; a interface oficial foi identificada, mas não houve campo correspondente nos artefatos locais.
- SICONFI retificações: 8 registros com `status_relatorio=RE`; quantidade de retificações confirmadas: indeterminada.
- SICONFI valores históricos por versão: não recuperados; mudanças por retificação: indeterminadas.
- CAPAG edições/anos-base: 2017, 2018, 2019, 2020, 2021, 2022, 2023 e 2024, com snapshots catalogados também em 2025 e 2026; 16 recursos e 2 recursos explicitamente catalogados como revisão.
- CAPAG mudanças metodológicas: a auditoria preserva a indicação oficial de revisão/edição, mas não converte diferenças de arquivo em classificação metodológica sem metadado específico.
- 4K: reproduzida; as diferenças numéricas frente ao CSV publicado são zero, salvo arredondamento de ponto flutuante inferior a 3e-14.
- Recalibração condicional: não aplicada, porque a primeira homologação, a versão histórica do valor e a disponibilidade point-in-time não foram recuperadas.
- Alterações de elegibilidade e valores em S1/S2/S3: 0 e 0; as três proxies foram preservadas.
- Risco de revisão: SICONFI parcial, CAPAG parcial e TSE/PNCP não mensurado nesta etapa.
- Trilhas: A não observada; B não observada; C parcial para histórico de arquivos e metadados; D observada para `data_status`, sem promoção a homologação.

## Contagens 4S.1 reproduzidas

| cenário | treino algum | treino cinco | interseção treino |
|---|---:|---:|---:|
| S1 | 1.574 | 273 | 718 |
| S2 | 1.574 | 273 | 718 |
| S3 | 1.554 | 273 | 718 |

Os valores foram lidos de `cobertura_recalculada.csv`; a geração da 4T não altera as matrizes.

## CAPAG

As edições e revisões estão em `capag/linha_tempo_edicoes.csv`, `capag/revisoes_identificadas.csv` e `capag/comparacao_edicoes.csv`. A catalogação temporal é preservada, mas `data_catalogo` não é afirmada como primeira disponibilidade pública.

## Contratos e limitações

F0, F1, F2 e F3 permanecem condicionais. Não houve expansão territorial, coleta em massa, treinamento ou modificação de E06.

Testes: 3 testes unitários direcionados passaram; pytest não estava instalado no ambiente e não foi executado. Verificações adicionais de hashes, contagens e preservação de E06 são executadas no checkpoint desta entrega.

E06 preservado: sim. Treinamento: não executado. Expansão territorial: não executada.

## Fontes

- [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/)
- [Histórico de declarações SICONFI](https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf)
- [CAPAG — Tesouro Transparente](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag)

**PRONTO PARA HOMOLOGAÇÃO FISCAL FINAL:** condicionado.
