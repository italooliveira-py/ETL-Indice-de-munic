# Contrato do desfecho

Para cada instrumento com origem em `data_assinatura`, `y_1_sem_desembolso_365 = 1` indica ausência de desembolso positivo observado até 365 dias; zero indica ocorrência positiva dentro da janela. O resultado é calculado somente para instrumentos maduros.

Os 242 instrumentos censurados por insuficiência de observação estão fora das partições de classificação e preservados separadamente. `data_observacao_desfecho` e `instrumento_censurado` são campos de auditoria, nunca preditores.
