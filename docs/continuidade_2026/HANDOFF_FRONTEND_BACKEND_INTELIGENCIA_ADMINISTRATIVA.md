# Handoff frontend/backend — Inteligência Administrativa

## Funcionalidades

| Capacidade | Estado |
|---|---|
| município, modalidade, instrumentos, eventos e transições | DISPONIVEL |
| episódios, durações, indicadores e referências | DISPONIVEL_COM_RESTRICOES |
| predicões retrospectivas e cobertura | DISPONIVEL_COM_RESTRICOES |
| dossiê administrativo | DISPONIVEL_COM_RESTRICOES |
| interface de previsão e replay | DEMONSTRATIVO/EXPERIMENTAL |
| motor online no frontend | BLOQUEADO |
| cenários calibrados e validação prospectiva | NAO_VALIDADO |

## Funções Python reais

Não há endpoints HTTP implementados neste estágio. O backend pode mapear `load_bundle`, `listar_municipios`, `listar_modalidades`, `listar_instrumentos`, `consultar_historico_instrumento`, `consultar_predicao_historica`, `consultar_cobertura_preditiva` e `gerar_dossie_administrativo` do consumidor 5Z. No pacote restrito, adicione `<raiz-do-pacote>\motor` ao `sys.path` e use `load_service`, `prever_instrumento` e `prever_lote` do motor 5AA.

Preserve os blocos `predicao_retrospectiva`, `replay_temporal_5aa`, `inferencia_experimental_5aa` e `previsao_operacional`. Não transforme replay em previsão nova nem `dias_estimados` em data garantida.

Campos experimentais aceitos: `id_instrumento`, `request_id`, `modalidade`, `ano_assinatura`, `data_assinatura` e `codigo_ibge` para M1. Modalidades: `CONTRATO DE REPASSE` e `CONVENIO`. Campos posteriores e desconhecidos são rejeitados.
