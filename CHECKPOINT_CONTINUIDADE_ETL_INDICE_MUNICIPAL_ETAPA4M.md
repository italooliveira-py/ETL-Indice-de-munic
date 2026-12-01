# Checkpoint de continuidade — Etapa 4M

**MATRIZES AUDITADAS:** 3.

**INSTRUMENTOS PRESERVADOS:** 5.359.

**COBERTURA S1:** 2.368 instrumentos, 44,19%.

**COBERTURA S2:** 2.295 instrumentos, 42,83%.

**COBERTURA S3:** 1.997 instrumentos, 37,26%.

**COBERTURA TREINO:** S1 720/3.711; S2 647/3.711; S3 349/3.711.

**COBERTURA VALIDAÇÃO:** 1.023/1.023 nos três cenários.

**COBERTURA TESTE:** 625/625 nos três cenários.

**MUNICÍPIOS COBERTOS:** SICONFI 217 na validação e 196 no teste; CAPAG varia por cenário e coorte, conforme `cobertura_por_municipio.csv`.

**SICONFI CONSTANTE:** causa identificada — os lags não cruzam a fronteira de elegibilidade dos instrumentos; 141 células mudam entre S2 e S3.

**DEPENDÊNCIA SICONFI/CAPAG:** explicável pelos calendários e não artificialmente demonstrada; permanece uma limitação de separação de efeitos.

**CENÁRIOS DIFERENTES:** sim, parcialmente — cobertura CAPAG e valores fiscais/CAPAG mudam.

**VIÉS DE COBERTURA:** evidenciado no treino e por coorte temporal; validação/teste estão integralmente cobertos.

**RISCO DE REVISÃO:** parcial/não verificável para SICONFI; parcial para CAPAG.

**TESTES:** verificações alternativas aprovadas; `pytest` indisponível; E06 verificado.

**E06 PRESERVADO:** sim.

**MATRIZ MULTIBASE APTA PARA EXPERIMENTO:** condicionada.

**PRÓXIMA AÇÃO RECOMENDADA:** não treinar ainda; decidir se a equipe aceita a concentração temporal e o risco de revisão, ou recuperar snapshots fiscais versionados antes de modelar.
