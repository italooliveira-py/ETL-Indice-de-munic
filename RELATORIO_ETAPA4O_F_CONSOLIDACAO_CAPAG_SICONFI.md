# Etapa 4O-F — Consolidação fiscal CAPAG e SICONFI

## Resultado executivo

A recuperação encontrou uma falha real de parsing CAPAG e demonstrou que os valores SICONFI anteriores a 2020 são recuperáveis pela API oficial, mas ainda apenas em uma POC pequena. A Trilha B foi executada: CAPAG permanece condicionada e SICONFI continua sem suporte suficiente para o treinamento completo.

Nenhuma matriz 4L, 4M, 4N ou E06 foi modificada. Não houve treinamento nem operações Git.

## A. CAPAG

Os XLSX modernos possuem explicitamente, nas abas `CAPAG Ano Base 2022/2023/2024/2025`, colunas como `2023 - Dívida Consolidada` e `2023 - Receita Corrente Líquida`. A normalização anterior produziu nulos porque o parser não associou de forma robusta as variantes de cabeçalho Unicode/layout em quatro níveis; a primeira perda ocorreu entre a aba XLSX e a tabela analítica normalizada, não na matriz 4L.

O novo extrator usa `header=3`, identifica as colunas oficiais e preserva arquivo, aba, ano-base e tipo de evidência. Resultado: 4.014 registros, 223 municípios, anos-base 2022–2025, com dívida consolidada bruta e RCL não nulas.

Os layouts antigos de 2018, 2019, 2020 e 2021 não foram artificialmente preenchidos: não possuem essas colunas numéricas no mesmo formato recuperável. Assim, a recuperação não amplia o suporte CAPAG numérico no treino 2008–2019.

As quatro classificações categóricas permanecem: `capag_classificacao`, `endividamento_classificacao`, `poupanca_corrente_classificacao` e `liquidez_classificacao`. Elas continuam categóricas, sem pontuação ordinal.

**Homologação B3:** condicionada. Os contratos têm integridade, mas a nova recuperação numérica cobre bases recentes e não resolve a limitação temporal do treino.

## B. SICONFI

O bloqueio do treino não foi causado primariamente pela regra de proxy. Os arquivos locais continham extratos de entrega e uma fotografia municipal-ano 2020–2024, mas não valores DCA anteriores a 2020. A POC consultou o endpoint oficial [SICONFI DCA](https://apidatalake.tesouro.gov.br/docs/siconfi/) com `id_ente` e `an_exercicio`, respeitando uma requisição por segundo.

Foram preservadas seis respostas JSON oficiais: três municípios PB (`2500106`, `2507507`, `2510907`) para 2018 e 2019, totalizando 6.694 itens brutos. O mapeamento conservador produziu seis linhas município-ano com:

- receita corrente bruta realizada;
- despesa corrente liquidada;
- caixa e equivalentes em 31/12;
- restos a pagar processados inscritos;
- restos a pagar não processados inscritos.

Restos a pagar foram mantidos separados; não foi criado um total artificial. Os indicadores recuperados são nível B: há conteúdo oficial e evento de consulta, mas a versão histórica pública e retificações não estão totalmente comprovadas.

A POC não foi ampliada para todos os municípios e não alterou as matrizes. Portanto, o suporte SICONFI do treinamento completo permanece 0.

## C. Cobertura antes e depois

| Fonte | Treino antes | Treino depois | Validação antes | Validação depois | Teste antes | Teste depois |
|---|---:|---:|---:|---:|---:|---:|
| CAPAG categórica S1 | 720 | 720 | 1.023 | 1.023 | 625 | 625 |
| CAPAG numérica | 0 | 0 | 0 | não promovida | 0 | não promovida |
| SICONFI integrado | 0 | 0 | 739 | 739 | 625 | 625 |
| SICONFI POC oficial | 0 | 0 na matriz | não aplicável | 6 linhas POC | não aplicável | 6 linhas POC |

“Depois” não significa que os valores POC foram incorporados às matrizes 4L; significa que foram recuperados e isolados para validação.

## D. Variáveis fiscais

Recuperadas na POC SICONFI: cinco campos, com restos separados. Informativas para futuro uso condicionado, mas sem suporte amostral suficiente no treino completo.

Recuperadas CAPAG numéricas: dívida consolidada bruta e receita corrente líquida, 4.014 registros em anos-base 2022–2025. Ainda não utilizáveis para aprendizado no treino histórico.

Descartadas da integração imediata: componentes CAPAG numéricos em anos-base antigos sem layout/valor demonstrado; qualquer valor sintético ou reconstrução por categoria.

## E. Comparabilidade e temporalidade

Os valores CAPAG novos são de layouts modernos, com possível revisão retrospectiva. A POC SICONFI usa DCA anual; contas de fluxo e estoque foram separadas e não houve soma de linhas acumuladas como fluxos independentes.

Não foi demonstrado PIT histórico A. CAPAG numérica recuperada é B/C conforme publicação e disponibilidade; SICONFI POC é B. O risco de revisão permanece parcial.

## F. Contratos fiscais preparados

Em `integracao/contratos_experimentos.json`:

- E0: Transferegov referência.
- E1: B3 CAPAG S1/S2/S3.
- E2: bloqueado até recuperar suporte SICONFI no treino.
- E3: bloqueado por ausência de suporte conjunto no treino.

## G. Testes

- Reconhecimento de layouts CAPAG: executado; campos numéricos encontrados nas abas modernas.
- POC SICONFI: seis respostas HTTP 200, hashes preservados, seis linhas de indicadores extraídos.
- Integridade E06: verificador `OK`, 5.359 linhas, 223 municípios, sem divergências.
- `pytest`: não disponível; suíte completa não declarada aprovada.
- Treinamento: não executado.

## Artefatos

Namespace: `dados/analitico/consolidacao_fiscal_multibase/versoes/4of1a7c9e3b5d0f2e6a8c/`.

Inclui rastreabilidade CAPAG, componentes recuperados, JSONs SICONFI originais, indicadores POC, comparabilidade contábil, diagnóstico de ausência, contratos e checksums.
