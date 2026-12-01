# RELATORIO ETAPA 5J - VINCULACAO DE HISTORICOS

## Escopo e integridade

A etapa auditou exclusivamente os 20 instrumentos da POC 5I, todos da Paraiba, sem ampliar a populacao, sem treinamento, sem previsoes, sem metricas preditivas e sem alterar E06 ou pacotes anteriores. A especificacao recebida tem 1.112 linhas e SHA-256 DA6189C7E8D77E1095215DB1373F2B14B6F4BC8532A4E14B7504248670E79A2D.

Pacote 5I referenciado: 5i1a9e3b7d5f0c2e6a8b; manifesto informa 20 instrumentos-piloto, 242 instrumentos de coorte, 122 municipios, 202 eventos financeiros positivos, zero historicos administrativos validados, EL-B e AF-C.

## Auditoria de identificadores

O `nr_convenio` e a chave de instrumento preservada pelo E06/5F.1. O `id_proposta` foi confirmado em 15/15 respostas atuais do modulo Discricionarias, mas isso demonstra apenas identidade dentro desse modulo. O OpenAPI de Gestao de Parcerias documenta `id_proposta`, `id_parceria`, `id_historico_proposta` e `id_historico_parceria`; nenhum desses IDs de parceria/historico foi recuperado para a coorte.

A nova hipotese testada em 5J foi `GET /parcerias/parceria?id_proposta=...` para os 15 IDs de proposta da POC que possuem esse campo. Todos retornaram HTTP 200 com `data=[]`; os cinco ancoras E06 nao possuem `id_proposta` e nao foram consultados por chave inventada. O resultado e incompatibilidade de vinculo nao comprovada, nao inexistencia historica.

## Resultado do piloto

- 15 instrumentos: P-C, entidade atual localizada no modulo Discricionarias, vinculo cross-module insuficiente.
- 5 instrumentos E06: P-D no recurso atual consultado, sem `id_proposta` disponivel.
- P-A: 0; P-B: 0; P-C: 15; P-D: 5; P-E: 0.
- Historico administrativo datado validado: 0.
- Transicoes positivas documentadas: 0.
- Tempos entre estados calculaveis: 0.

## Eventos e financeiro

Os 202 eventos financeiros herdados foram preservados como eventos positivos observados, vinculados por `nr_convenio` no artefato 5I. Nenhuma nova censura foi criada: a ausencia de linha nao foi convertida em evento negativo ou censura. A cobertura permanece AF-C.

## Gates

- GATE J1: C - correspondencia nao comprovada entre modulos; a identidade dentro do modulo Discricionarias e A, mas nao autoriza integracao com Gestao de Parcerias.
- GATE J2: C - apenas snapshots/campos de evento candidatos, sem sequencia historica validada.
- GATE J3: C - apenas eventos financeiros positivos observados.
- GATE J4: A/B permanecem V2; C/D/E permanecem V3, conforme 5I. Nenhum alvo foi liberado para modelagem.

## Decisao

A Etapa 5J nao recuperou a prova necessária para transformar os historicos administrativos em base preditiva verificavel. A identificacao atual do instrumento e parcial entre modulos; a recuperacao do historico administrativo e nao comprovada; as transicoes nao sao observaveis; e a observabilidade financeira continua parcial. Recomenda-se nao iniciar a proxima etapa automaticamente.

**PACOTE 5I REFERENCIADO:** 5i1a9e3b7d5f0c2e6a8b; SHA conforme checksums do pacote.

**FONTES OFICIAIS CONSULTADAS:** 5 recursos oficiais documentados; 1 nova rota consultada em 15 consultas dirigidas.

**ENDPOINTS HISTORICOS INVESTIGADOS:** 2 rotas historicas documentadas no OpenAPI; nao consultadas por ausencia de IDs prerequisitos.

**RECURSOS HISTORICOS RECUPERADOS:** nenhum registro historico administrativo; OpenAPI preservado na 5I.

**MODULOS COMPATIVEIS COM E06:** E06/5F.1 internamente; Discricionarias somente para snapshot atual de 15 IDs.

**MODULOS INCOMPATIVEIS:** nenhum declarado formalmente; Gestao de Parcerias permanece com compatibilidade cross-module nao comprovada.

**IDENTIFICADORES AUDITADOS:** nr_convenio, id_proposta, id_parceria, id_historico_proposta, id_historico_parceria, id_desembolso, cd_ibge_recebedor.

**VINCULOS K-A:** 3 no grafo; **VINCULOS K-B:** 2; **VINCULOS K-C:** 1; **VINCULOS K-D:** 0.

**PILOTO:** 20 instrumentos. **P-A:** 0. **P-B:** 0. **P-C:** 15. **P-D:** 5. **P-E:** 0.

**INSTRUMENTOS COM HISTORICO DATADO:** 0.

**EVENTOS ADMINISTRATIVOS VALIDADOS:** 0.

**TRANSICOES POSITIVAS DOCUMENTADAS:** 0.

**TEMPOS ENTRE ESTADOS CALCULAVEIS:** 0.

**INSTRUMENTOS COM COBERTURA FINANCEIRA COMPROVADA:** 0 para cobertura integral; 154 com eventos positivos observados herdados.

**CENSURAS VALIDAS:** 0.

**MODALIDADES COMPATIVEIS:** CONVENIO e CONTRATO DE REPASSE apenas no escopo do piloto; compatibilidade historica administrativa nao comprovada.

**TERMO DE COMPROMISSO:** nao demonstrado no piloto.

**MUNICIPIOS COM HISTORICO DE PROGRESSAO VINCULAVEL:** 0.

**ATIVIDADES DA EQUIPE:** delegadas; recebidas/verificadas: 0.

**TESTES:** descritos no checkpoint; verificacoes independentes executadas.

**TREINAMENTO:** nao. **METRICAS PREDITIVAS:** nao. **NOVAS DEPENDENCIAS:** nao. **OPERACOES GIT:** nao.

**PACOTES ANTERIORES PRESERVADOS:** sim.

**PROXIMA ETAPA RECOMENDADA:** solicitar evidencia oficial concreta da chave cross-module ou encerrar a modelagem administrativa; manter apenas analises descritivas de eventos positivos observados.
