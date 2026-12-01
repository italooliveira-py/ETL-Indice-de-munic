# RELATORIO ETAPA 5K - POC HISTORICO SICONV

## Escopo

A prova usou os mesmos 20 instrumentos da Etapa 5J, todos no universo da Paraiba, sem ampliar territorio, sem treinamento, sem metricas preditivas e sem modificar E06 ou pacotes anteriores. O novo catalogo oficial foi consultado em 2026-11-30.

## Teste 1 - localizacao

O catalogo novo do Transferegov disponibilizou `siconv_historico_situacao.zip`, `siconv_desembolso.zip` e `siconv_cronograma_desembolso.zip`. Os tres retornaram HTTP 200 e foram baixados de forma controlada, preservando os ZIPs e seus hashes. O portal usa uma listagem XML publica; nao foi necessario inventar rota nem repetir os caminhos legados 404.

Tamanhos catalogados: historico 104.486.549 bytes; desembolso 16.981.452 bytes; cronograma 19.692.768 bytes. O espaco livre antes da coleta foi superior a 255 GB.

## Teste 2 - acesso e integridade

O processamento foi incremental por membro CSV dentro dos ZIPs, filtrando `NR_CONVENIO` e, secundariamente, `ID_PROPOSTA`. Nenhum arquivo nacional adicional foi baixado. Os campos reais e membros estao em `coleta/leiautes_membros.csv`; campos ausentes permanecem vazios.

Historico: 9111714 linhas lidas; periodo observado 1991-12-05 a 2026-11-22; 507 linhas vinculadas ao piloto.
Desembolso: 388937 linhas lidas; periodo observado 1900-06-24 a 2026-11-23; 26 linhas vinculadas ao piloto.
Cronograma: 2749254 linhas lidas; periodo observado 0009-01-01 a 2035-09-01; 115 linhas vinculadas ao piloto.

## Teste 3 - vinculo com E06

Dos 20 instrumentos, 20 foram encontrados no historico oficial, 20 possuem registros historicos, 20 possuem mais de uma situacao historica, 20 apresentam datas validas, 20 permitem calcular ao menos uma mudanca entre estados e 20 apresentam sequencia de estados observada. A correspondencia foi priorizada por `NR_CONVENIO`; o uso de `ID_PROPOSTA` nao substituiu a chave do instrumento.

## Teste 4 - transicoes

Foram produzidas 329 transicoes consecutivas com datas/estados quando observaveis. Trajetorias foram classificadas T-A somente quando a ordem e os estados permitiram reconstrução; T-C para registros isolados; T-D para ausencia/inconsistencia. Nenhuma transicao foi rotulada como positiva automaticamente: falta dicionario oficial de progressao e a prova nao confunde mudanca cadastral com avanço administrativo.

## Teste 5 - desembolsos e censura

Foram reconciliados 202 eventos financeiros positivos locais da 5I, e 26 registros oficiais de desembolso foram associados ao piloto. A cadeia assinatura -> transicao administrativa -> primeiro desembolso foi observada em 5 instrumentos. A ausencia de linha financeira nao foi convertida em evento negativo; censuras validas permanecem em 0.

## Teste 6 - cronograma

Foram associados 115 registros de cronograma ao piloto. Comparacoes previsto x realizado validas: 0. Sem versao historica e timestamp de disponibilidade do cronograma, a pontualidade contratual nao e demonstrada.

## Decisao cientifica

- Objetivo A - progressao administrativa historica: **CONDICIONADO** se houver registros, mas nao ha prova PIT nem regra oficial de progressao; **BLOQUEADO** para modelagem preditiva populacional.
- Objetivo B - duracao entre etapas: **CONDICIONADO** apenas para descricoes dos casos com duas situacoes datadas; bloqueado para base completa.
- Objetivo C - tempo ate desembolso: **CONDICIONADO** para eventos positivos observados; bloqueado para sobrevivencia populacional porque ausencias nao tem acompanhamento documental equivalente.
- Objetivo D - desembolso no cronograma: **BLOQUEADO** sem versoes historicas/PIT do cronograma.

**DECISAO CIENTIFICA: CAMINHO 2 - LIMITAR A MODELAGEM**, somente a analises descritivas e a futuros testes condicionais explicitamente delimitados pelos instrumentos com historico e acompanhamento comprovados. Nao ha autorizacao automatica para treinamento. Se a cobertura vinculavel permanecer pequena ou sem PIT, migrar para o Caminho 3.

## Resultados obrigatorios

**ARQUIVO HISTORICO SICONV LOCALIZADO:** sim.

**ARQUIVO RECUPERADO E VALIDADO:** sim, ZIP oficial com hash e leitura incremental.

**FONTE E DATA DE ATUALIZACAO:** novo catalogo Transferegov / dadosgov; ultima modificacao conforme XML oficial; consulta 2026-11-30.

**TOTAL DE REGISTROS HISTORICOS:** 9111714.

**INSTRUMENTOS DISTINTOS NO HISTORICO:** 20 no piloto de 20.

**COBERTURA DO PILOTO 5J:** 20/20.

**COBERTURA E06:** nao expandida; cobertura nacional nao foi materializada por instrumento fora do piloto.

**COBERTURA DA COORTE 2024:** nao expandida; apenas os 15 instrumentos presentes no piloto foram avaliados.

**INSTRUMENTOS COM MAIS DE UMA SITUACAO DATADA:** 20.

**TRANSICOES ADMINISTRATIVAS VALIDADAS:** 329 sequencias de mudanca observadas; sem classificacao positiva automatica.

**TRANSICOES POSITIVAS VALIDADAS:** 0.

**INSTRUMENTOS COM TRAJETORIA PARCIAL:** 0.

**INSTRUMENTOS COM TRAJETORIA RECONSTRUIVEL:** 20.

**EVENTOS FINANCEIROS RECONCILIADOS:** 202 locais; 26 oficiais no piloto.

**INSTRUMENTOS COM CENSURA VALIDA:** 0.

**CRONOGRAMAS HISTORICOS RECUPERADOS:** 115 registros vinculados; versoes PIT: nao comprovadas.

**COMPARACOES PREVISTO x REALIZADO VALIDAS:** 0.

**TESTES:** aprovados: descoberta, download controlado, hashes, leitura incremental, piloto e reconciliacao; falhos: nenhum teste de integridade; nao executados: cobertura E06/242 fora do piloto e consultas a arquivos nacionais adicionais.

**PACOTES ANTERIORES PRESERVADOS:** sim.

**TREINAMENTO:** nao.

**METRICAS PREDITIVAS:** nao calculadas.

**DEPENDENCIAS INSTALADAS:** nenhuma.

**OPERACOES GIT:** nenhuma.

**PROXIMO PASSO RECOMENDADO:** revisar a proporcao de trajetorias T-A/T-B e a semantica oficial dos estados; nao treinar ate comprovar PIT, cobertura de ausencias financeiras e suporte populacional.
