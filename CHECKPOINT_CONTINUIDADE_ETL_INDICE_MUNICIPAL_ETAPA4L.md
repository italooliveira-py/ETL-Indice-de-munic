# Checkpoint de continuidade — Etapa 4L

**MATRIZES EXPERIMENTAIS CRIADAS:** SIM — S1, S2 e S3.

**PREDITORES FISCAIS RECUPERADOS:** 4 SICONFI (`receita_total_realizada`, `despesa_total_liquidada`, `caixa_equivalentes`, `restos_pagar_total`) e 6 CAPAG/componentes.

**CLASSIFICAÇÕES CAPAG INTEGRADAS:** 2.368 instrumentos em S1; 2.295 em S2; 1.997 em S3, preservadas como categorias.

**COBERTURA S1:** 2.368 instrumentos com algum complementar; SICONFI 1.364; CAPAG 2.368; ambas 1.364.

**COBERTURA S2:** 2.295 instrumentos com algum complementar; SICONFI 1.364; CAPAG 2.295; ambas 1.364.

**COBERTURA S3:** 1.997 instrumentos com algum complementar; SICONFI 1.364; CAPAG 1.997; ambas 1.364.

**COBERTURA CONJUNTA:** 1.364 instrumentos em cada cenário; 25,45% da população E06.

**RISCO DE REVISÃO:** parcial para CAPAG e não quantificável para a fotografia SICONFI.

**TESTES:** 2 contratos manuais aprovados; `pytest` não disponível; suíte não declarada aprovada.

**PACOTE E06 PRESERVADO:** SIM.

**PRONTO PARA EXPERIMENTO MULTIBASE:** CONDICIONADO — matrizes disponíveis para análise de sensibilidade, não para interpretação como PIT histórico comprovado.

**PRÓXIMA AÇÃO:** revisar as proxies com a equipe metodológica e, antes de modelar, recuperar snapshots versionados ou aceitar formalmente o risco de revisão retrospectiva.
