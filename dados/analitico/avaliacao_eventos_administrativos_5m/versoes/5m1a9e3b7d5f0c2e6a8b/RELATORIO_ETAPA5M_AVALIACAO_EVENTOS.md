# RELATORIO ETAPA 5M - AVALIACAO DE EVENTOS ADMINISTRATIVOS

## Populacao e fontes

Foram preservados 5.601 instrumentos e 223 municipios. O historico 5L foi lido sem nova coleta: 154.567 registros, 29 estados e 148.966 pares. A populacao E06 contem somente instrumentos celebrados; a coorte 2024 foi mantida no mesmo universo fixo. Para datas de assinatura, E06/5F.1 tipados diretamente foram a fonte autoritativa: 554 valores serializados na matriz 5L diferem, e a 5L foi preservada sem modificacao.

## Inventario semantico

Estados auditados: 29. Classes documentais: S-A=10, S-B=18, S-C=0, S-D=1. Fases: pre-celebracao e formalizacao foram separadas de execucao e prestacao de contas. A classificacao nao usa a ordem numerica dos codigos nem promove inferencia a semantica oficial.

## Alvo A

O marco inicial candidato e PROPOSTA_CADASTRADA. A data final e data_assinatura de E06/5F.1, nao um preditor. A1 tem 5526 intervalos retrospectivos nao negativos, 3 negativos/inconsistentes e 72 faltantes. A selecao por desfecho esta presente. A1 = V2; A2 = V3, pois nao ha propostas nao celebradas, canceladas ou ainda abertas com acompanhamento para formar o denominador.

## Alvo B

Os cinco candidatos sao: EM_EXECUCAO, AGUARDANDO_PRESTACAO_CONTAS, INADIMPLENTE, PRESTACAO_CONTAS_CONCLUIDA, PRESTACAO_CONTAS_APROVADA. O mais promissor e EM_EXECUCAO: estado S-A, fase pos-celebracao, relevante para execucao, com evento observado apos assinatura em 4473 dos elegiveis B1. A ausencia do estado nao e rotulo negativo. Censura valida = 0; reingressos, reversoes e empates estao tabelados por candidato. B = V2.

## PIT, vazamento e baselines

As datas de ocorrencia existem, mas nao ha timestamp de registro, publicacao ou disponibilidade. Assim, a reconstrucao retrospectiva descritiva e possivel, mas a simulacao de previsoes passadas e a validacao temporal permanecem nao comprovadas. A matriz de riscos proibe assinatura como preditor de A, eventos futuros como preditores e ausencia de estado como negativo.

## Decisao

O alvo B e prioritario para uma futura validacao temporal independente, mas somente de forma condicional. O alvo A fica restrito a A1 descritivo ate que uma populacao de propostas nao celebradas seja recuperada. Nao houve treinamento, previsao, metricas, novos downloads, novas dependencias ou Git.

## Resultado obrigatorio

ESTADOS ADMINISTRATIVOS AUDITADOS: 29.
ESTADOS COM SEMANTICA S-A: 10.
ESTADOS COM SEMANTICA S-B: 18.
ESTADOS SEM SIGNIFICADO COMPROVADO: 1.
ESTADOS PRE-CELEBRACAO: 12.
ESTADOS POS-CELEBRACAO: 13.
ESTADOS INDETERMINADOS: 1.
ALVO A - MARCO INICIAL IDENTIFICADO: sim.
ALVO A - MARCO FINAL IDENTIFICADO: sim.
ALVO A - INSTRUMENTOS COM INTERVALO VALIDO: 5526.
ALVO A - INTERVALOS INCONSISTENTES: 3.
ALVO A - POPULACAO NAO CELEBRADA DISPONIVEL: nao.
ALVO A - SELECAO POR DESFECHO: presente.
ALVO A - VIABILIDADE: A1=V2; A2=V3.
ALVO B - ESTADOS CANDIDATOS: EM_EXECUCAO, AGUARDANDO_PRESTACAO_CONTAS, INADIMPLENTE, PRESTACAO_CONTAS_CONCLUIDA, PRESTACAO_CONTAS_APROVADA.
ALVO B - ESTADO MAIS PROMISSOR: EM_EXECUCAO.
ALVO B - MARCO INICIAL: assinatura do instrumento, desenho B1.
ALVO B - INSTRUMENTOS ELEGIVEIS: ver tabela por estado; EM_EXECUCAO=5368.
ALVO B - EVENTOS OBSERVADOS: ver tabela por estado; EM_EXECUCAO=4473.
ALVO B - INSTRUMENTOS SEM EVENTO: ver tabela por estado; EM_EXECUCAO=895.
ALVO B - CENSURA VALIDA: 0.
ALVO B - REINGRESSOS: tabelados por candidato.
ALVO B - EMPATES TEMPORAIS: tabelados por candidato; nao ordenados artificialmente.
ALVO B - VIABILIDADE: V2.
PIT COMPROVADO PARA PREDITORES: parcial, nao.
ALVO PRIORITARIO RECOMENDADO: B, condicional.
JUSTIFICATIVA CIENTIFICA: B possui estado de execucao semanticamente sustentado e evento observavel; falta PIT e censura completa. A sofre selecao por celebracao e falta de denominador nao celebrado.
PROXIMA ETAPA RECOMENDADA: recuperar uma coorte de propostas acompanhadas antes da celebracao e/ou snapshots PIT oficiais antes de qualquer treinamento.
TREINAMENTO: nao.
METRICAS PREDITIVAS: nao calculadas.
NOVAS DEPENDENCIAS: nenhuma.
OPERACOES GIT: nenhuma.
PACOTES ANTERIORES PRESERVADOS: sim.
