# Checkpoint de continuidade — Etapa 4N

**DECISÃO DE VIABILIDADE:** B.

**JUSTIFICATIVA:** SICONFI tem 0 observações no treino completo; CAPAG categórica tem suporte de duas classes em 720/647/349 instrumentos nos cenários S1/S2/S3.

**TRILHA EXECUTADA:** B — contratos de subamostra.

**CENÁRIO RECOMENDADO:** S1 para CAPAG, com S2/S3 como sensibilidade.

**VARIÁVEIS FISCAIS UTILIZÁVEIS:** 4 classificações CAPAG em subamostra: `proxy_capag_classificacao`, `proxy_endividamento_classificacao`, `proxy_poupanca_corrente_classificacao`, `proxy_liquidez_classificacao`.

**VARIÁVEIS EXCLUÍDAS:** 6 no treinamento completo — quatro SICONFI por ausência total no treino; `proxy_divida_consolidada_bruta` e `proxy_receita_corrente_liquida` por nulidade total.

**COBERTURA DE TREINO:** S1 720, S2 647, S3 349 com CAPAG; SICONFI 0 nos três.

**COBERTURA DE VALIDAÇÃO:** CAPAG 1.023 e SICONFI 739 nos três cenários.

**COBERTURA DE TESTE:** CAPAG 625 e SICONFI 625 nos três cenários.

**CLASSES NO TREINAMENTO:** CAPAG S1 Y=1 595/Y=0 125; S2 528/119; S3 270/79. SICONFI: sem população de treino.

**MUNICÍPIOS REPRESENTADOS:** 223 na população; CAPAG treinável em 204/196/164 municípios em S1/S2/S3.

**COMPARAÇÃO EM POPULAÇÃO COMUM:** condicionada; possível para CAPAG em subamostras, impossível para SICONFI no treino completo.

**MATRIZES EXPERIMENTAIS PREPARADAS:** sim, por referência às matrizes 4L e contratos de IDs.

**RISCO TEMPORAL:** presumido para todas as proxies; risco de revisão parcial/não verificável.

**RISCO DE REVISÃO:** parcial.

**TESTES:** verificações alternativas executadas; `pytest` indisponível; E06 preservado e verificado.

**E06 PRESERVADO:** sim.

**PRONTO PARA MODELAGEM MULTIBASE:** condicionado — somente CAPAG em subamostra, sem liberar SICONFI como preditor treinável na população completa.

**PRÓXIMA AÇÃO RECOMENDADA:** revisão metodológica dos contratos B3 e definição explícita da subamostra CAPAG antes de qualquer treinamento.
