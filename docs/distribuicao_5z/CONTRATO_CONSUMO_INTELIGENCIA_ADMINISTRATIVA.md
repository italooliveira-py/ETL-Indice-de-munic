# Contrato de consumo — Inteligência Administrativa 5Z

O bundle 5Z é somente leitura e combina as versões 5V (`5v1a9e3b7d5f0c2e6a8b`) e 5X (`5x1a9e3b7d5f0c2e6a8b`). Todas as respostas carregam o estado da informação.

## Estados

| Estado | Uso |
|---|---|
| `DISPONIVEL` | Há registros para a consulta. |
| `RETROSPECTIVO` | Resultado preditivo pré-calculado da 5X, condicionado a evento observado. |
| `EXPERIMENTAL` | Capacidade descrita, mas não validada operacionalmente. |
| `BLOQUEADO` | Operação impedida no bundle, como inferência 5Y sem desserialização controlada. |
| `INDISPONIVEL` | Não há linha persistida para o filtro; não significa duração zero. |

## Operações

| Operação | Parâmetros | Fonte | Estado |
|---|---|---|---|
| `listar_municipios` | `codigo_ibge` opcional | `dim_municipio` | DISPONIVEL |
| `listar_modalidades` | `modalidade` opcional | `dim_modalidade` | DISPONIVEL |
| `listar_instrumentos` | município, modalidade, limite | `fato_instrumento` | DISPONIVEL/INDISPONIVEL |
| `consultar_historico_instrumento` | `id_instrumento` | fatos 5V | DISPONIVEL/INDISPONIVEL |
| `consultar_indicadores_administrativos` | município, modalidade | `agg_historico_municipal` | DISPONIVEL/INDISPONIVEL |
| `consultar_referencia_estadual` | modalidade, evento, método, UF | `agg_referencia_estadual` | DISPONIVEL/INDISPONIVEL |
| `consultar_predicao_historica` | `id_instrumento`, partição opcional | `fato_predicao_historica` | RETROSPECTIVO/INDISPONIVEL |
| `consultar_cobertura_preditiva` | município, modalidade | `cobertura_preditiva` | DISPONIVEL/INDISPONIVEL |
| `prever_tempo_administrativo` | payload experimental | — | BLOQUEADO |
| `gerar_dossie_administrativo` | município, modalidade, instrumento opcional | 5V + 5X | DISPONIVEL/INDISPONIVEL |

## Predição

O alvo é a duração, em dias, entre assinatura e a primeira observação subsequente de `EM_EXECUCAO`, condicionada ao evento elegível observado. Não é primeiro pagamento, início físico, conclusão, duração total ou probabilidade.

As predições 5X são retrospectivas e o teste 2022–2023 foi reutilizado no desenvolvimento. `TERMO DE COMPROMISSO` está presente no histórico 5V, mas não possui modelo/predição 5X.

## Ausências e erros

Uma ausência retorna `INDISPONIVEL`, listas vazias e aviso explicativo. O consumidor não deve preencher valor substituto, zero ou MAE.
