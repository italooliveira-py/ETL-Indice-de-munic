# Entrega 1 — Auditoria e integração fiscal com CAPAG

## Escopo e proveniência

Foram coletados 16 recursos XLSX do conjunto oficial `capag-municipios` do Tesouro Transparente, além do JSON do catálogo CKAN. Os arquivos originais estão preservados em `dados/bruto/capag_historica/originais/`, com URL, identificador do recurso, tamanho, SHA-256, `created` e `last_modified` do CKAN.

As publicações cobrem anos-base 2017–2025. Foram preservadas as revisões e as múltiplas posições do mesmo ano-base; a seleção histórica somente aceita `data_disponibilidade <= data_corte` e escolhe a publicação mais recente dentro do corte por município/ano-base.

Fonte: https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=capag-municipios

## Inventário fiscal

O Índice Fiscal existente usa, sem alteração, dependência de transferências, restos a pagar/receita, caixa/receita, pressão de pessoal e resultado orçamentário relativo, com winsorização e percentis anuais conforme `config/indice_contexto_municipal.v0.json`.

O SICONFI já disponível no ETL fornece DCA e RGF para receita, transferências, despesa, pessoal, restos a pagar, caixa e RCL de pessoal. A CAPAG adiciona, nas planilhas modernas, Dívida Consolidada, RCL, Caixa Bruto, Insuficiência de Caixa e Obrigações Financeiras. Dívida Consolidada Bruta e Líquida não foram colapsadas: a coluna líquida permanece ausente quando não há campo oficial correspondente.

## Base normalizada PB

Versão final: `dados/analitico/fiscal_capag/versoes/04ecd89636b8fd9832d7/`.

- 5.566 linhas de publicações/município/ano/aba.
- 223 municípios distintos da Paraíba.
- 223 municípios em cada ano-base de 2017 a 2025.
- 0 duplicidades na chave `(resource_id, sheet_name, codigo_ibge, ano_base)`.
- 0 datas de disponibilidade ausentes após enriquecimento do manifesto CKAN.
- Classificações mantidas como texto (`A`, `B`, `C`, `D`, `A+`, `B+`, `n.d.`, `n.e.`); nenhuma pontuação numérica CAPAG foi criada.
- Componentes financeiros observados em 72,1% das linhas; a ausência concentra-se nos layouts antigos de 2017–2021.

Hashes da versão final:

- `capag_municipios_pb.csv`: `0dad41980c61b88e859f01bc377716be3778beef2de8b8481a5c2d75f5b8030e`
- `capag_municipios_pb.parquet`: `8dcc9cbbb8bc71f732a5e88d7eee657588914d9f60ff925567ad55c672c6930aa`
- `manifesto.json`: `8478e4e070af0d18595418761ee032f05458494a3acfcfdeae57dae98f9d3fffc`

## Comparação descritiva

Na junção com os 1.115 registros do Índice Fiscal publicado para 2020–2024, houve 1.115 correspondências CAPAG. A distribuição da CAPAG selecionada na data atual foi:

| Ano | A/A+ | B/B+ | C | D | n.d./n.e. |
|---|---:|---:|---:|---:|---:|
| 2020 | 23 | 35 | 155 | 0 | 10 |
| 2021 | 8 | 63 | 141 | 5 | 6 |
| 2022 | 7 | 26 | 137 | 1 | 52 |
| 2023 | 23 | 9 | 120 | 0 | 71 |
| 2024 | 19 | 28 | 87 | 0 | 89 |

A correlação de Spearman exploratória entre o Índice Fiscal e os campos CAPAG disponíveis foi 0,313 para Dívida Consolidada Bruta e 0,198 para RCL. Esses números são descritivos, não validam equivalência metodológica e não selecionam modelo.

## Indicadores candidatos

O módulo `fiscal_experimental.py` calcula apenas variáveis candidatas:

- `divida_bruta_sobre_rcl`;
- `divida_liquida_sobre_rcl`, quando a dívida líquida existir;
- `liquidez_imediata_proxy`, quando disponibilidades e restos a pagar existirem;
- `poupanca_corrente_proxy`, quando receita e despesa correntes existirem.

Denominadores inválidos produzem `NA`, nunca zero. Componentes calculados pelo projeto são marcados como `calculado_projeto_nao_classificacao_capag` e não substituem o Índice Fiscal nem uma classificação oficial.

## Testes e limitações

Os 4 testes novos da Entrega 1 passaram. A suíte regressiva existente deve continuar sendo executada no ambiente x64 aprovado; os quatro erros históricos da suíte E05 permanecem independentes e correspondem aos artefatos ausentes já registrados nas auditorias anteriores.

Limitações: layouts antigos não trazem os componentes monetários usados nas planilhas modernas; revisões do mesmo ano-base não são equivalentes entre si; `n.d.` e `n.e.` são estados oficiais/textuais e não podem ser tratados como uma classe ordinal; a data de referência SICONFI descrita no CKAN não equivale automaticamente à data de publicação do arquivo.

## Checkpoint

Entrega 1 concluída para revisão. A Entrega 2 não foi iniciada. Nenhum aplicativo foi modificado, nenhum artefato publicado foi alterado e não foram executados commit, push, merge, rebase, reset, clean ou fetch.
