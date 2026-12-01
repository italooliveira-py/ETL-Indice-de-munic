# Plano de recuperação dos dados grandes e não versionados

Este documento separa arquivos que não devem entrar no commit de continuidade. Os hashes abaixo foram calculados localmente no snapshot auditado; não houve nova coleta.

## Arquivos grandes individualmente identificados

| Caminho relativo | Bytes | SHA-256 | Fonte/estratégia |
|---|---:|---|---|
| `dados/analitico/poc_historico_siconv_5k/versoes/5k1a9e3b7d5f0c2e6a8b/coleta/brutos/siconv_historico_situacao.zip` | 104.486.549 | `a69bd3c34809063b3210cb236baa530b40d350b380691c30f61528b3a7dd55c9` | API pública Transferegov: `https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/siconv_historico_situacao.zip` |
| `dados/bruto/emendas_temporais_auditoria/originais/emendas-parlamentares.csv` | 70.392.139 | `84c20f0de6e51e8b41168d7b47666d0d31a58c8558c92b9a7efdae6650efaae7` | Tesouro Transparente; URL registrada em `dados/bruto/emendas_temporais_auditoria/originais/manifesto_coleta.json` |
| `dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b/originais/votacao_candidato_munzona_2004.zip` | 41.242.913 | `902483586e4541a3415c5f2f50d865271493a9a1d4968b06d4f0138aef55d631` | TSE Portal de Dados Abertos; fonte registrada em `inventario_fontes.csv` |
| `dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b/originais/votacao_candidato_munzona_2008.zip` | 42.670.412 | `8e54af745a95f18f66158f711232bf9668e2df57694137db28fbab567216763f` | TSE Portal de Dados Abertos |
| `dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b/originais/votacao_candidato_munzona_2012.zip` | 57.792.613 | `9a369573ea67f06caf03e44de29a9e710c5bc3d344b8d30d24f89c9004d9cf6c` | TSE Portal de Dados Abertos |
| `dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b/originais/votacao_candidato_munzona_2016.zip` | 60.594.613 | `1be9bad725bf2869470cc8553727c19fc09a305c40cb1c0240056f24fbf1cdd1` | TSE Portal de Dados Abertos |
| `dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b/originais/votacao_candidato_munzona_2020.zip` | 57.815.640 | `a8a32d46e813dfd2c3ba032b0df4faaa57fc567ef3c4a5a73fc50d9a5e680763` | TSE Portal de Dados Abertos |

## Diretórios que exigem cópia de segurança

| Diretório relativo | Arquivos | Tamanho aproximado | Motivo |
|---|---:|---:|---|
| `dados/bruto/` | 27 | 261,75 MiB | fontes brutas locais e originais |
| `dados/analitico/poc_historico_siconv_5k/` | 20 | 136,93 MiB | ZIPs nacionais e derivados da POC |
| `dados/analitico/tse_historico_municipal/` | 24 | 250,70 MiB | bases eleitorais históricas; fora do modelo principal |
| `dados/analitico/ampliacao_historica_siconfi/` | 436 | 87,70 MiB | extratos e artefatos históricos SICONFI |
| `dados/analitico/homologacao_contabil_siconfi/` | 426 | 62,04 MiB | validações e dados contábeis derivados |

## Procedimento de recuperação

1. Obter a fonte oficial usando a URL registrada no manifesto da etapa.
2. Salvar o arquivo no caminho relativo indicado pelo pacote.
3. Calcular SHA-256 antes de extração ou transformação.
4. Comparar bytes e hash com o inventário da etapa.
5. Extrair somente após a conferência.
6. Executar os testes de integridade e registrar data, versão e ambiente.

## Cópias de segurança

Os dados brutos e nacionais não são reproduzíveis apenas a partir do código local: dependem da disponibilidade futura das fontes e de suas versões. Devem existir pelo menos duas cópias controladas, com acesso restrito, manifesto e checksum. O clone Git não será considerado backup desses arquivos.

Não incluir esses arquivos no staging atual.
