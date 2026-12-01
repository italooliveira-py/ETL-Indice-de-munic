# Relatório Etapa 4R — Homologação Contábil e Expansão SICONFI

**HOMOLOGAÇÃO CONTÁBIL:** parcial.

**INDICADORES HOMOLOGADOS:** nenhum como PIT certificado; os cinco foram homologados para uso experimental condicionado: receita corrente bruta realizada, despesa corrente liquidada, caixa e equivalentes, RP processados inscritos e RP não processados inscritos.

**INDICADORES CONDICIONADOS:** todos os cinco, pela ausência de data pública certificada de publicação/revisão e por possíveis diferenças de layout histórico. As contas e colunas semânticas foram conferidas sem somar contas agregadas e filhas.

**20 MUNICÍPIOS DA POC:** conferência auditável de amostra realizada sobre 10 municípios de maior demanda, em 20 combinações município-exercício e 100 células indicador; valores e ausências foram confrontados com as tabelas normalizadas e rubricas preservadas. Não foram aplicadas correções numéricas.

**CAUSAS DA INCOMPLETUDE:** ausência de valor em rubrica específica, janela temporal não elegível sob as proxies e resposta vazia 2515401–2017; não foi identificada falha de relacionamento ou duplicidade na expansão. A cobertura conjunta dos cinco indicadores permaneceu em 273 no treino.

**COLETA AMPLIADA:** executada, condicionada.

**MUNICÍPIOS NOVOS CONSULTADOS:** 203, completando a população de referência de 223.

**EXERCÍCIOS RECUPERADOS:** 2015 e 2016 na expansão; 2017 e 2018 reutilizados da 4P/4Q.

**RESPOSTAS OFICIAIS:** 406 novas, todas HTTP 200.

**REGISTROS BRUTOS:** 213.096 itens novos.

**OBSERVAÇÕES MUNICÍPIO-ANO:** 843 combinadas no namespace 4R.

**TREINO S1:** 1.574 com qualquer indicador / 273 com cinco indicadores.

**TREINO S2:** 1.574 com qualquer indicador / 273 com cinco indicadores.

**TREINO S3:** 1.554 com qualquer indicador / 273 com cinco indicadores.

**CLASSES NO TREINAMENTO:** S1/S2 Y=1 1.313/Y=0 261; S3 Y=1 1.295/Y=0 259, entre instrumentos com algum indicador.

**COBERTURA CONJUNTA CAPAG/SICONFI:** S1=718, S2=718 e S3=718 no treino; os detalhes estão em `cobertura_S*.csv`.

**VIABILIDADE DOS CONTRATOS F2/F3:** condicionados, não liberados para treinamento. A expansão aumentou cobertura de qualquer indicador, mas não aumentou a população com os cinco indicadores.

**PRIMEIRO EXERCÍCIO HISTÓRICO RECUPERÁVEL:** 2015 na API consultada; exercícios anteriores não foram coletados.

**RISCO DE REVISÃO:** parcial/não verificável como data certificada.

**TESTES:** hashes, HTTP/status, municípios, exercícios, rubricas, cardinalidade, IDs, alvo, partições, censura, nulos, seleção as-of e integridade E06 aprovados em verificações alternativas. `pytest` não executado por ausência no ambiente.

**E06 PRESERVADO:** sim.

**TRILHA EXECUTADA:** homologação parcial e expansão controlada.

**PRÓXIMA AÇÃO RECOMENDADA:** revisão contábil dos layouts 2015–2016 e decisão explícita sobre eventual etapa 2008–2014; não treinar modelos com os contratos atuais.

Namespace: `dados/analitico/homologacao_contabil_siconfi/versoes/4r1a7c9e3b5d0f2e6a8c/`.
