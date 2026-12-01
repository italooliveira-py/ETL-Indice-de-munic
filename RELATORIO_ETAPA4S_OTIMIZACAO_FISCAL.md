# Relatório Etapa 4S — Harmonização Contábil e Otimização Fiscal

**SICONFI — INDICADORES AUDITADOS:** receita corrente bruta realizada; despesa corrente liquidada; caixa e equivalentes; restos a pagar processados inscritos; restos a pagar não processados inscritos.

**SICONFI — CAUSAS DOS NULOS:** respostas vazias identificadas nos JSONs, ausência da rubrica/coluna necessária e bloqueio temporal da seleção as-of. Não foi identificada perda silenciosa por duplicidade, relacionamento municipal ou conversão numérica. A diferença histórica “273” foi um erro do diagnóstico 4R: a matriz 4R já possuía 1.622 instrumentos S1 com cinco indicadores.

**SICONFI — CORREÇÕES DE PARSER:** reprocessamento controlado realizado; nenhuma correção de valor foi necessária. Os valores 4S coincidem integralmente com 4R por indicador e cenário.

**SICONFI — EQUIVALÊNCIAS CONTÁBEIS:** parciais/condicionadas. Contas-raiz, quadros e colunas semânticas são rastreáveis; não há comprovação de data pública certificada ou histórico completo de retificações.

**SICONFI — TREINO S1:** 1.574 com algum indicador e 1.622 com cinco indicadores.

**SICONFI — TREINO S2:** 1.574 com algum indicador e 1.622 com cinco indicadores.

**SICONFI — TREINO S3:** 1.554 com algum indicador e 1.622 com cinco indicadores.

**SICONFI — INSTRUMENTOS ADICIONAIS RECUPERADOS:** 0 em relação aos valores 4R; a 4S corrigiu a leitura do diagnóstico de completude. Não houve nova coleta.

**CAPAG — CAMPOS QUALIFICADOS:** `capag_classificacao`, `endividamento_classificacao`, `poupanca_corrente_classificacao`, `liquidez_classificacao`, `divida_consolidada_bruta` e `receita_corrente_liquida`.

**CAPAG — COMPONENTES NUMÉRICOS:** 4.014 registros, 223 municípios, anos-base 2022–2025; não são tratados como preditores historicamente disponíveis em 2015–2019.

**CAPAG — CONTRATO F1:** mantido condicionado.

**SICONFI — CONTRATO F2:** mantido condicionado por proxy temporal e cobertura parcial no treino.

**FISCAL CONJUNTO — CONTRATO F3:** mantido condicionado; S1/S2=718 IDs de treino comuns e S3=718, com risco temporal não certificado.

**COBERTURA CONJUNTA CAPAG/SICONFI:** valores por cenário e partição estão em `contratos_fiscais_F0_F3.csv`; os mesmos IDs foram usados dentro de cada comparação.

**CLASSES NO TREINAMENTO:** F2 S1/S2 Y=1 1.313/Y=0 261; F2 S3 Y=1 1.295/Y=0 259. F1/F3 permanecem com 595/125 e 593/125, respectivamente.

**DISPONIBILIDADE TEMPORAL:** SICONFI permanece nível C/proxy quando não há data certificada; CAPAG permanece condicionada às edições e anos-base documentados.

**RISCO DE REVISÃO:** parcial/não verificável.

**DEFASAGENS — EVIDÊNCIAS A INVESTIGAR:** documentação oficial de divulgação, histórico de versões/retificações, data de status para DCA histórico e distinção operacional entre DCA, RGF e RREO. Nenhuma recalibração foi executada.

**TESTES:** hashes, rastreabilidade, rubricas, conversão, duplicidades, estoques/fluxos, nulos, seleção as-of, cardinalidade, alvo, partições, censura e integridade E06 aprovados em verificações independentes. `pytest` não executado por ausência no ambiente.

**E06 PRESERVADO:** sim.

**TRILHA EXECUTADA:** harmonização parcial.

**PRÓXIMA AÇÃO RECOMENDADA:** corrigir o relatório/diagnóstico 4R em revisão documental futura e obter evidência externa de disponibilidade temporal antes de qualquer treinamento.

Namespace: `dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c/`.
