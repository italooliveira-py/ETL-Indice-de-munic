# Pacote de modelagem E06

Pacote isolado para a equipe de modelagem, derivado do benchmark ampliado 4C. Não contém treinamento, seleção de modelo ou integração do aplicativo.

As partições principais são `train.parquet` (3.711), `validation.parquet` (1.023) e `test.parquet` (625). `capag_subset.parquet` (720) é um recorte restrito e separado; `excluded_censored.parquet` contém os 242 instrumentos sem maturidade observável.

O alvo é `y_1_sem_desembolso_365`. Os preditores principais são os campos de histórico Transferegov listados em `feature_eligibility.csv`. Identificadores, datas de auditoria, censura e o alvo não podem entrar como preditores.

Use caminhos relativos a este diretório e valide `checksums.sha256` antes do uso. A publicação é parcial: o desfecho e as partições estão auditados, mas a reconciliação point-in-time dos preditores permanece condicionada.
