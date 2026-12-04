# Dicionário de dados 5Z

## Chaves

| Entidade | Chave lógica | Relacionamento |
|---|---|---|
| Município | `codigo_ibge` / `municipio_id` | `fato_instrumento.codigo_ibge` |
| Instrumento | `instrument_id` | eventos, transições e episódios por `instrument_id` |
| Evento | `event_key` | instrumento por `instrument_id` |
| Transição | `transition_key` | instrumento por `instrument_id` |
| Episódio | `episode_key` | instrumento por `instrument_id` |
| Predição | `id_predicao` | instrumento por `id_instrumento` |

## Unidades e estados

- Datas permanecem ISO-8601 na serialização JSON.
- `duration_days`, `days_between`, `y_real_dias`, `y_previsto_dias` e métricas de erro são dias.
- `modalidade` é texto oficial preservado da origem.
- `codigo_ibge` é normalizado para sete dígitos apenas na consulta/serialização.
- `status_disponibilidade` não é medida numérica e deve ser exibido junto do valor.

## Cobertura

O universo administrativo contém 223 municípios. O teste 5X contém 194 municípios com predição e 29 sem qualquer predição. O número 171 representa municípios presentes em alguma combinação município-modalidade sem predição, não o mesmo denominador dos 29.
