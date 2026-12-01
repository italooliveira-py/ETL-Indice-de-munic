# Etapa 4L — Primeira matriz multibase com proxies temporais

## Resultado executivo

Foram criadas três matrizes experimentais com 5.359 instrumentos, 223 municípios e as mesmas partições/rótulos do E06. As junções são à esquerda e não houve preenchimento de ausência com zero.

Os valores fiscais são reais e locais, provenientes da fotografia municipal-ano `dados/visualizacao/indices_contexto_municipal.parquet`, que contém valores derivados do SICONFI. Como essa fotografia não é um snapshot histórico versionado, os campos foram classificados como proxy C. As classificações e componentes CAPAG foram integrados com calendários hipotéticos explícitos, também como C. Nenhum campo foi promovido a PIT comprovado A.

## A. Valores disponíveis

Preditores SICONFI integrados:

- `proxy_receita_total_realizada`
- `proxy_despesa_total_liquidada`
- `proxy_caixa_equivalentes`
- `proxy_restos_pagar_total`

Campos CAPAG integrados:

- `proxy_capag_classificacao`
- `proxy_endividamento_classificacao`
- `proxy_poupanca_corrente_classificacao`
- `proxy_liquidez_classificacao`
- `proxy_divida_consolidada_bruta`
- `proxy_receita_corrente_liquida`

## B. Regras aplicadas

| Fonte | Cenário | Regra | Evidência | Limitação |
|---|---|---|---|---|
| SICONFI | S1 | fim do ano-base + 120 dias | C | mediana de `data_status`, sem prova de publicação |
| SICONFI | S2 | fim do ano-base + 123 dias | C | P75 de evento de status |
| SICONFI | S3 | fim do ano-base + 150 dias | C | P90 de evento de status |
| CAPAG | S1 | 31/jan do ano de publicação | C | calendário anual hipotético |
| CAPAG | S2 | 30/jun do ano de publicação | C | calendário anual hipotético |
| CAPAG | S3 | 31/dez do ano de publicação | C | calendário anual hipotético |

As regras não utilizaram o alvo de desembolso e não promovem proxy a evidência histórica comprovada.

## C. Cobertura por cenário

| Cenário | SICONFI | CAPAG | Ambas | Qualquer complementar |
|---|---:|---:|---:|---:|
| S1 | 1.364 | 2.368 | 1.364 | 2.368 (44,19%) |
| S2 | 1.364 | 2.295 | 1.364 | 2.295 (42,83%) |
| S3 | 1.364 | 1.997 | 1.364 | 1.997 (37,26%) |

## D. Cobertura por partição

| Cenário | Partição | N | SICONFI | CAPAG | Ambas | Qualquer |
|---|---|---:|---:|---:|---:|---:|
| S1 | treino | 3.711 | 0 | 720 | 0 | 720 |
| S1 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 |
| S1 | teste | 625 | 625 | 625 | 625 | 625 |
| S2 | treino | 3.711 | 0 | 647 | 0 | 647 |
| S2 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 |
| S2 | teste | 625 | 625 | 625 | 625 | 625 |
| S3 | treino | 3.711 | 0 | 349 | 0 | 349 |
| S3 | validação | 1.023 | 739 | 1.023 | 739 | 1.023 |
| S3 | teste | 625 | 625 | 625 | 625 | 625 |

## E. Idade das informações

As idades completas por variável estão em `idade_por_fonte.csv`. Como a tabela de auditoria é longa, suas contagens são célula-fonte, não instrumentos únicos. A seleção as-of mantém somente disponibilidade estimada anterior ou igual à assinatura.

## F. Risco de revisão

- SICONFI: risco posterior não quantificável; a fotografia atual pode refletir retificações.
- CAPAG: revisões são conhecidas em alguns recursos; para as demais, o risco é possível e não nulo.
- `versao_original_comprovada` permanece falso nas células experimentais.
- Valores atuais não são apresentados como reconstruções históricas certificadas.

## G. Diagnóstico de integração

Os motivos detalhados estão em `motivos_integracao.csv`. A ausência decorre principalmente de: períodos anteriores à cobertura local 2020–2024 do painel fiscal, data estimada posterior à assinatura e ausência de valor municipal-ano. Não foram identificadas multiplicações de instrumentos.

## H. Testes e preservação

- Contratos manuais do novo módulo: 2/2 aprovados.
- `pytest`: indisponível no Python x64; a suíte não foi declarada aprovada.
- Matrizes S1/S2/S3: 5.359 linhas e IDs únicos em cada arquivo.
- E06: verificador preservou 5.359 linhas, 223 municípios, 0 divergências de hash e nenhum treinamento.
- Nenhuma operação Git foi executada.

## Arquivos

Namespace: `dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/`.

Inclui matriz de referência Transferegov, matrizes S1/S2/S3, metadados longos de elegibilidade, cobertura, idade, riscos, regras, manifesto e checksums.
