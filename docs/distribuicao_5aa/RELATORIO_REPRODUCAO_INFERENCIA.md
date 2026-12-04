# Reprodução da inferência — 5AA

O gerador compara cada uma das 1.542 linhas persistidas da 5X com uma nova
execução do modelo M1 autenticado, mantendo identificador, modalidade, ano,
IBGE, partição e modelo.

- Tolerância absoluta: `1e-9` dias.
- Fonte persistida: `fato_predicao_historica.parquet` da 5X.
- Modelo de reprodução: `M1_RandomForest_log1p_com_ibge` da 5Y.
- Resultado: ver `resultados/reproducao_5x_m1.parquet` e seu manifesto.

O replay temporal separado usa M2 sobre 947 linhas de validação e 595 linhas
de teste. A validação representa a seleção experimental; o teste é
`TESTE_REUTILIZADO_DESCRITIVO`. Nenhum dos dois é chamado de validação
prospectiva.
