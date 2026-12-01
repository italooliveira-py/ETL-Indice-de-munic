# RELATORIO ETAPA 5N - VALIDACAO TEMPORAL EM_EXECUCAO

## Resultado

A populacao fixa contem 5.601 instrumentos e 223 municipios: 5.359 maduros E06 e 242 da coorte 2024. O alvo foi definido sem alterar a 5M: primeira entrada em EM_EXECUCAO posterior a data_assinatura.

## Datas e evento

As 554 divergencias de assinatura foram auditadas individualmente. Classes: D-A=0, D-B=554, D-C=0, D-D=0. A data direta E06/5F.1 permanece a referencia. Houve alteracao da duracao em 550 casos, da elegibilidade B1 em 3 e da relacao anterior/simultanea/posterior em 3; casos ainda inexplicados: 0. A classificacao do evento e E-A=4473, E-B=15, E-C=218, E-D=0, E-E=895, E-F=0. Nao houve imputacao ou conversao de E-C em evento futuro.

## Sem evento e acompanhamento

Os 895 instrumentos E-E foram auditados individualmente. C-A=0, C-B=0, C-C=763, C-D=132, C-E=0. A ausencia de EM_EXECUCAO nao foi transformada em negativo. Censuras validas: 0. Eventos concorrentes e estados terminais estao no catalogo proprio.

## Preditores H0 e gates

Preditores PIT-A candidatos: modalidade, codigo_ibge, ano_origem. PIT-B/C/D/E: valor_global_assinatura=PIT-B, data_previsao=PIT-E, historico_instrumentos_maduros=PIT-B, historico_atrasados=PIT-B, historico_eventos_financeiros=PIT-B, historico_valor_desembolsado=PIT-B, capag=PIT-E, siconfi=PIT-E, tse=PIT-E, pncp=PIT-E. A disponibilidade de eventos historicos nao prova disponibilidade publica na data original. Gates: N1=N1-B, N2=N2-A, N3=N3-C, N4=N4-B, N5=N5-B.

## Decisao

CAMINHO 2 - MANTER ANALISE CONDICIONAL. O evento EM_EXECUCAO tem semantica e primeira ocorrencia verificaveis, mas N3-C impede censura valida e N4-B limita o conjunto PIT. A base nao esta liberada para treinamento. A proxima evidencia necessaria e prova de completude/acompanhamento individual e snapshots PIT das variaveis H0.

## Resumo obrigatorio

POPULACAO TOTAL: 5601.
ELEGIVEIS B1: 5368.
DIVERGENCIAS DE DATA AUDITADAS: 554.
D-A: 0.
D-B: 554.
D-C: 0.
D-D: 0.
E-A - EVENTO APOS ASSINATURA: 4473.
E-B - EVENTO NA ASSINATURA: 15.
E-C - EVENTO ANTERIOR A ASSINATURA: 218.
E-D - INCONSISTENCIA: 0.
E-E - SEM EVENTO OBSERVADO: 895.
E-F - INELEGIVEL: 0.
EVENTOS CONCORRENTES DOCUMENTADOS: 26106 linhas / 5574 instrumentos.
INSTRUMENTOS COM ACOMPANHAMENTO C-A: 0.
INSTRUMENTOS C-B: 0.
INSTRUMENTOS C-C: 763.
INSTRUMENTOS C-D: 132.
INSTRUMENTOS C-E: 0.
CENSURAS VALIDAS: 0.
PREDITORES PIT-A: modalidade, codigo_ibge, ano_origem.
PREDITORES PIT-B/C/D/E: valor_global_assinatura=PIT-B, data_previsao=PIT-E, historico_instrumentos_maduros=PIT-B, historico_atrasados=PIT-B, historico_eventos_financeiros=PIT-B, historico_valor_desembolsado=PIT-B, capag=PIT-E, siconfi=PIT-E, tse=PIT-E, pncp=PIT-E.
COBERTURA POR PARTICAO: ver cobertura_por_particao.csv; particoes E06 preservadas.
HORIZONTES COM COBERTURA VALIDA: nenhum; diagnosticos 30/90/180/365 sem rotulos negativos.
GATE N1: N1-B.
GATE N2: N2-A.
GATE N3: N3-C.
GATE N4: N4-B.
GATE N5: N5-B.
DECISAO CIENTIFICA: CAMINHO 2.
TREINAMENTO: nao executado.
METRICAS PREDITIVAS: nao calculadas.
NOVAS DEPENDENCIAS: nenhuma.
OPERACOES GIT: nenhuma.
PACOTES ANTERIORES: preservados.
PROXIMA ACAO: obter evidencia de acompanhamento/censura e snapshots PIT antes de preparar treinamento.
