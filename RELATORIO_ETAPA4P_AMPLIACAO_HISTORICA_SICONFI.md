# Relatório Etapa 4P — Ampliação Histórica do SICONFI

## Resultado

**EXERCÍCIOS INVESTIGADOS:** 2017 e 2018, lote inicial S1.

**EXERCÍCIOS COM VALORES:** 2017 e 2018. O ano de 2017 possui valores para 203 municípios e 2018 para 204.

**MUNICÍPIOS CONSULTADOS:** 204.

**MUNICÍPIOS COM VALORES:** 204 no conjunto dos exercícios; 203 em 2017 e 204 em 2018.

**REQUISIÇÕES REALIZADAS:** 408, todas HTTP 200; respostas brutas preservadas por município/exercício, com URL, horário, contagem e SHA-256. Foram recuperados 280.991 itens brutos e 407 observações município-ano normalizadas; uma resposta HTTP 200 não continha itens fiscais e permaneceu como ausência.

**INDICADORES RECONSTRUÍDOS:** receita corrente bruta realizada; despesa corrente liquidada; caixa e equivalentes; restos a pagar processados inscritos; restos a pagar não processados inscritos. Restos permanecem separados e receita corrente bruta não é tratada como RCL.

**PRIMEIRO EXERCÍCIO COM VALORES:** 2017 neste lote; a data inicial geral da API não foi inferida como início da informação fiscal.

**COBERTURA TREINO ANTES:** zero para valores numéricos SICONFI.

**COBERTURA TREINO DEPOIS:** S1: 718 instrumentos com despesa/caixa/RP processado, 609 com RP não processado e 319 com receita; S2/S3: 716, 608 e 319, respectivamente. Os valores por indicador, classe e município estão em `cobertura_particao_S*.csv`.

**COBERTURA VALIDAÇÃO:** 957/1.023 para receita, despesa, caixa e RP processado (93,5484%); 828/1.023 para RP não processado (80,9384%), em todos os cenários.

**COBERTURA TESTE:** 575/625 para receita, despesa, caixa e RP processado (92%); 521/625 para RP não processado (83,36%), em todos os cenários.

**CLASSES NO TREINAMENTO:** S1 Y=1 593/Y=0 125; S2 e S3 Y=1 591/Y=0 125, entre instrumentos com algum indicador.

**MUNICÍPIOS NO TREINAMENTO:** 203 em cada cenário entre instrumentos com algum indicador.

**COBERTURA CONJUNTA COM CAPAG:** registrada por cenário e partição em `cobertura_particao_S*.csv`; o campo conta somente a interseção da linha com algum valor SICONFI e classificação CAPAG existente no E06, sem promover componente posterior a PIT.

**DEFASAGEM MEDIANA DOS INDICADORES:** não mensurada empiricamente como publicação certificada; as matrizes usam proxies S1=120, S2=123 e S3=150 dias após 31/12, conforme contrato anterior. A idade por instrumento é preservada quando aplicável.

**RISCO DE REVISÃO:** parcial/indeterminado, pois a resposta DCA não fornece nesta coleta uma data pública certificada de publicação ou histórico de revisões.

**COMPARABILIDADE CONTÁBIL:** condicionada. As contas-raiz e semânticas da POC foram reproduzidas; não foram criadas equivalências entre leiautes nem somadas contas agregadas e filhas.

**TESTES:** contratos da normalização executados por verificações alternativas da biblioteca padrão; `pytest` não executado porque está ausente no Python 3.12 x64. Verificações de hashes, cardinalidade, IDs, nulos, partições, alvo e censura executadas no checkpoint.

**PACOTE E06 PRESERVADO:** sim; somente leituras foram realizadas sobre o E06 e o 4O-F.

**MATRIZ FISCAL PRONTA PARA QUALIFICAÇÃO:** condicionada; há suporte real e substancial, porém os valores concentram-se em 2017–2018, usam proxy de disponibilidade e não cobrem integralmente os cinco indicadores.

**TRILHA EXECUTADA:** B — recuperação parcial com suporte de treinamento.

**PRÓXIMA AÇÃO RECOMENDADA:** qualificar a comparabilidade e, se autorizada, ampliar para 2015–2016 apenas após confirmar disponibilidade oficial; não treinar modelos nesta etapa.

## POC 4O-F

As seis respostas anteriores permanecem preservadas em 4O-F e não foram alteradas. A extração continua distinguindo fluxo anual, estoque em 31/12, receita corrente bruta e os dois tipos de restos a pagar.

## Artefatos

O namespace `dados/analitico/ampliacao_historica_siconfi/versoes/4p1a7c9e3b5d0f2e6a8c/` contém respostas brutas, manifesto de consultas, valores normalizados, dicionário de rubricas, regras temporais, matrizes S1/S2/S3, coberturas por variável/partição/ano/município, distribuição de classes, diagnóstico de revisão, README e hashes.

Não houve treinamento nem operação Git.
