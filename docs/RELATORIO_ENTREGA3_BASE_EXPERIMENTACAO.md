# Relatório da Entrega 3 — Base de experimentação

## A. Resumo executivo

A base estrutural foi construída em namespace isolado, sem treinamento preditivo e sem alteração do aplicativo, dos índices publicados ou das bases de origem. A grade município-ano tem 1.115 observações, 223 municípios e cinco anos. A base de instrumentos consolida 24.662 snapshots em 5.601 instrumentos únicos.

O pacote é adequado para diagnóstico e preparação, mas o primeiro benchmark permanece condicionado: a disponibilidade exata, no instante de previsão, de todos os preditores fiscais ainda não é demonstrada para cada instrumento.

## B. Fontes integradas

- Transferegov temporal `95534890b62018db9922`: instrumentos e histórico anual de maturidade, censura e atrasos.
- CAPAG/SICONFI `04ecd89636b8fd9832d7`: classificações textuais e componentes oficiais, selecionados por ano-base e disponibilidade.
- Índice Fiscal publicado: preservado, sem recalcular fórmula.
- PNCP e TSE: apenas inventário das variáveis/cobertura já presentes nos artefatos existentes; nenhuma nova coleta.
- Emendas e IBGE MUNIC: preservados, mas fora dos preditores do primeiro benchmark.

## C. Base município-ano

`municipio_ano_experimentacao.parquet` possui chave única `(codigo_ibge, ano)`, 223 municípios × 5 anos, sem duplicidades. Os campos do Índice Fiscal permanecem no bloco A; os campos `capag_*` distinguem classificação e componentes, sem transformar classificação em escore; `exec_*` representa o histórico anterior do Transferegov.

As classificações CAPAG estão disponíveis nas 1.115 linhas pelo critério de última publicação disponível até o fim do ano. Os componentes quantitativos têm cobertura de 223/1.115, pois a disponibilidade histórica oficial desses componentes é mais restrita. Ausências foram mantidas como nulos.

## D. Base de instrumentos

`instrumentos_elegiveis.parquet` contém uma linha por `nr_convenio`, sem usar snapshots como instrumentos independentes: 5.601 instrumentos únicos, 3.711 maduros e 1.890 censurados. Entre os maduros, há 2.840 desfechos positivos e 871 negativos conforme o contrato temporal existente. Para censurados, `desfecho_365` permanece nulo e a censura é sinalizada separadamente.

O instante de previsão foi registrado como a data de origem/assinatura apenas como referência operacional; o artefato não presume que ela prove a disponibilidade de todos os preditores. Por isso, `preditores_temporais_status` permanece parcial e a elegibilidade do benchmark não é declarada concluída.

## E. Comparação fiscal

Os blocos A (Índice Fiscal), B (CAPAG oficial), C (componentes fiscais) e D (histórico anterior) foram mantidos separados. Não há escore CAPAG numérico nem combinação arbitrária. A matriz de cobertura e as correlações candidatas estão nos artefatos versionados.

## F. Diagnósticos estatísticos

Foram produzidos cobertura por variável, correlações numéricas, contagens de classes e distribuição temporal. A base de instrumentos abrange origens de 2008 a 2024; qualquer divisão 2020–2022/2023/2024 exige filtro adicional por coorte e embargo de 365 dias. O pacote propõe essa divisão apenas como diagnóstico condicionado, sem executar modelos.

## G. Validação temporal

O contrato preserva maturidade e censura, exclui o próprio histórico futuro e não inclui emendas como preditor. A CAPAG selecionada para cada município-ano respeita `data_disponibilidade <= 31/12/ano`. Ainda há limitação metodológica: a data de disponibilidade dos campos derivados do Índice Fiscal e a adequação exata de todos os preditores à data de assinatura precisam ser reconciliadas antes do benchmark.

## H. Testes

Os três testes focais da Entrega 3 passaram com `unittest`: seleção CAPAG no corte, unicidade/preservação de nulos município-ano e deduplicação/censura de instrumentos. Também foram executadas verificações de unicidade, códigos IBGE, ausência de CAPAG futura e nulos do desfecho censurado. `pytest` não está instalado neste interpretador; isso é uma limitação de execução, não falha do contrato testado. Erros históricos E05 devem continuar sendo reportados separadamente.

## I. Pendências

- **P0:** nenhuma alteração destrutiva ou quebra de contrato identificada.
- **P1:** comprovar disponibilidade point-in-time dos preditores fiscais por instrumento e definir coortes válidas.
- **P2:** completar inventário formal PNCP/TSE no relatório de benchmark e avaliar sensibilidade com emendas.

## J. Artefatos e checkpoint

Namespace: `dados/analitico/experimentacao/versoes/f8a9894666b48088ba77/`.

Inclui Parquets analíticos, CSVs de elegibilidade/cobertura/dicionário, diagnósticos JSON, proposta de splits e manifesto com hashes. Nenhum commit, push, merge, rebase, reset, fetch ou limpeza foi executado.

**BASE MUNICÍPIO-ANO:** VALIDADA

**BASE DE INSTRUMENTOS:** PARCIAL

**PREDITORES TEMPORAIS:** PARCIAIS

**DESFECHO 365 DIAS:** VALIDADO

**CAPAG POINT-IN-TIME:** PARCIAL

**PRONTO PARA BENCHMARK:** CONDICIONADO

**PRÓXIMA AÇÃO RECOMENDADA:** reconciliar a disponibilidade point-in-time dos preditores fiscais e aprovar uma rodada específica de benchmark, mantendo emendas e IBGE MUNIC fora da especificação principal.
