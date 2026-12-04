# Mapa de relacionamentos 5Z

```text
dim_municipio (codigo_ibge)
        |
        v
fato_instrumento (instrument_id, codigo_ibge, modalidade)
        |--------------------|---------------------|
        v                    v                     v
fato_evento          fato_transicao       fato_episodio_analise_externa

fato_instrumento.instrument_id = fato_predicao_historica.id_instrumento
fato_predicao_historica.modelo_id = dim_modelo_preditivo.modelo_id
codigo_ibge + modalidade = cobertura_preditiva.codigo_ibge + modalidade
modalidade + evento_id + metodo = agg_referencia_estadual
```

Consultas de histórico mantêm os filhos como listas no dossiê. Não se faz join plano entre fatos um-para-muitos para contar instrumentos.
