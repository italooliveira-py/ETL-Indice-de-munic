# RELATORIO ETAPA 5L

## Populacao e particoes

Foram auditados 5.601 IDs unicos de 223 municipios: 5.359 instrumentos maduros do E06 e 242 instrumentos da coorte 2024. As particoes E06 foram preservadas: 3.711 treino, 1.023 validacao e 625 teste. Nao houve duplicidade na uniao populacional.

## Historico e semantica

O leitor reutilizado da 5K percorreu somente os tres ZIPs brutos ja preservados. Foram encontrados historicos para 5.601/5.601 instrumentos, com 154.567 registros, 29 estados observados e 148.966 pares consecutivos. Os estados foram catalogados sem substituir a codificacao oficial.

As classes de transicao observadas sao: S-A=0, S-B=0, S-C=0, S-D=148.966. P=0, R=0, T=0, A=0 e N=148.966. A classificacao N e deliberada: nao foi localizado glossario oficial ou regra de progressao que permita transformar estados em evento positivo/adverso.

As trajetorias foram classificadas como H-A=27, H-B=5.574, H-C=0 e H-D=0. H-B decorre principalmente de estados distintos no mesmo dia, cuja ordem nao e identificavel. Nao houve inferencia de ordem, semantica ou alvo.

## Datas, duracoes e PIT

Nao ha data invalida ou futura na auditoria de timestamps. Foram identificadas 76.024 ocorrencias de evento anterior a assinatura, preservadas como anomalia a investigar. Entre 148.966 intervalos, 111.613 foram compativeis e 37.353 inconsistentes com o campo de dias da fonte; a comparacao foi mantida como diagnostico, nao como correcao.

As datas de evento existem, mas nao foram demonstrados timestamp de registro, publicacao ou disponibilidade. Portanto o PIT historico nao esta comprovado. Ausencia de prova nao foi tratada como inexistencia.

## Financeiro e censura

Foram encontrados 4.483 instrumentos com 9.344 eventos financeiros oficiais. O acompanhamento foi F-A para 4.483 e F-C para 1.118; F-B e F-D nao foram atribuidos. Censura valida: 0. Ausencia de evento nao foi convertida em zero nem em censura.

## Cronogramas

Foram encontrados 24.847 registros para 5.601 instrumentos. A classificacao foi CR-C para todos: ha cronograma, mas nao ha metadado de versao/disponibilidade PIT. CR-A e comparacoes planejado-realizado validas: 0.

## Viabilidade dos alvos

A, B, C, D e E permanecem condicionados a evidencia semantica, PIT e/ou acompanhamento completo. F permanece bloqueado para composicao municipal historicamente comprovada. A matriz de viabilidade registra A=V3, B=V2, C=V3, D=V3, E=V3 e F=V4.

## Decisao cientifica e restricoes

Decisao: Caminho 2, investigacao descritiva/condicional. Nao houve treinamento, ajuste, metricas preditivas, nova coleta, nova dependencia ou operacao Git. E06, 5F.1 e as demais versoes anteriores foram somente lidos e preservados. A Etapa 5L nao seleciona modelo para producao.
