# Relatório Etapa 4Q — Qualificação e Expansão Histórica do SICONFI

## Síntese

**RECONCILIAÇÃO 408/407:** a diferença é causada exclusivamente por `2515401–2017`. A consulta foi HTTP 200, `count=0`, `items=[]`, sem contas presentes. O registro foi preservado no manifesto e classificado como resposta vazia; não houve descarte de uma observação fiscal válida.

**COMPARABILIDADE CONTÁBIL:** parcial/condicionada. As cinco séries usam contas-raiz e colunas semânticas explícitas; não há soma de contas-filhas. Receita bruta permanece distinta de RCL; despesa liquidada permanece distinta de empenhada/paga; restos processados e não processados permanecem separados.

**POC 2015–2016:** parcial. Foram consultados 20 municípios priorizados por demanda potencial, 40 respostas HTTP 200 e 25.189 itens brutos. Os valores foram normalizados e integrados sem preencher ausências.

**MUNICÍPIOS CONSULTADOS:** 20 na POC; a demanda foi calculada sobre os 204 municípios S1 do treinamento.

**EXERCÍCIOS RECUPERADOS:** 2015 e 2016 na POC; 2017 e 2018 preservados da 4P.

**VALORES CONTÁBEIS RECUPERADOS:** 447 observações município-ano na base combinada 2015–2018 do namespace 4Q.

**INDICADORES QUALIFICADOS:** receita corrente bruta realizada, despesa corrente liquidada, caixa e equivalentes, restos a pagar processados inscritos e restos a pagar não processados inscritos.

**TREINO S1 ANTES:** até 718 instrumentos por indicador.

**TREINO S1 DEPOIS:** 898 instrumentos com algum indicador e 273 com os cinco indicadores.

**TREINO S2/S3 DEPOIS:** S2: 896 com algum indicador e 273 com os cinco; S3: 890 com algum indicador e 273 com os cinco.

**CLASSES NO TREINAMENTO:** entre instrumentos com algum indicador: S1 Y=1 741/Y=0 157; S2 Y=1 739/Y=0 157; S3 Y=1 734/Y=0 156.

**MUNICÍPIOS NO TREINAMENTO:** 203 entre instrumentos com algum indicador nos três cenários.

**COBERTURA CONJUNTA CAPAG/SICONFI:** no treino, S1=718, S2=716 e S3=716 instrumentos; valores detalhados em `cobertura_S*.csv`.

**PRIMEIRO EXERCÍCIO FISCAL RECUPERÁVEL:** 2015 na POC dirigida; isso não prova cobertura nacional nem disponibilidade para todos os municípios.

**CONTRATOS FISCAIS:** F0 referência; F1, F2 e F3 condicionados. Não há base para declarar treinamento estatístico viável apenas por cobertura descritiva.

**RISCO DE REVISÃO:** parcial/indeterminado; a API consultada não fornece data pública certificada de publicação nem histórico completo de retificações.

**VAZAMENTO TEMPORAL DIRETO:** não identificado nas seleções as-of verificadas; a data de disponibilidade é proxy de encerramento + 120/123/150 dias e não deve ser tratada como PIT certificado.

**TESTES:** verificações independentes de hashes, reconciliação, cardinalidade, IDs, alvo, partições, nulos, rubricas e seleção temporal executadas. `pytest` não executado por ausência no Python x64.

**E06 PRESERVADO:** sim.

**TRILHA EXECUTADA:** recuperação parcial com expansão dirigida.

**PRÓXIMA AÇÃO RECOMENDADA:** qualificar os 20 municípios e layouts 2015–2016 manualmente antes de qualquer ampliação para os demais 184 municípios ou para 2008–2014; instalar pytest somente mediante autorização separada.

## Artefatos

Namespace: `dados/analitico/qualificacao_expansao_siconfi/versoes/4q1a7c9e3b5d0f2e6a8c/`.

Contém reconciliação 408/407, matriz de demanda, manifesto de consultas, respostas brutas, valores normalizados, dicionário contábil, equivalências condicionadas, matrizes S1/S2/S3, coberturas, contratos, regras temporais, README e hashes.

Não houve treinamento nem operações Git.
