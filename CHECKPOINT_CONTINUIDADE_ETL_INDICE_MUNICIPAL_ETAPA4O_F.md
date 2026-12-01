# Checkpoint de continuidade — Etapa 4O-F

**CAPAG — COMPONENTES NUMÉRICOS:** parcialmente recuperados.

**CAPAG — CAUSA DOS NULOS:** parser anterior não reconheceu variantes de cabeçalho/layout moderno; os XLSX possuem os campos nas abas CAPAG Ano Base modernas. Layouts antigos não possuem os mesmos campos recuperáveis.

**CAPAG — CLASSIFICAÇÕES HOMOLOGADAS:** 4 condicionadas — CAPAG, endividamento, poupança corrente e liquidez.

**CAPAG — CONTRATO B3:** condicionado.

**CAPAG — TREINO S1:** 720, Y=1 595/Y=0 125, 204 municípios.

**CAPAG — TREINO S2:** 647, Y=1 528/Y=0 119, 196 municípios.

**CAPAG — TREINO S3:** 349, Y=1 270/Y=0 79, 164 municípios.

**SICONFI — CAUSA DO TREINO ZERO:** ausência de valores históricos anteriores a 2020 nos arquivos locais; extratos eram metadados, não valores.

**SICONFI — PRIMEIRO EXERCÍCIO COM VALORES:** 2018 na POC oficial, para três municípios.

**SICONFI — INDICADORES HISTÓRICOS RECUPERADOS:** 5 campos POC: receita, despesa liquidada, caixa, restos processados e restos não processados.

**SICONFI — TREINO ANTES:** 0.

**SICONFI — TREINO DEPOIS:** 0 na matriz completa; POC isolada com 3 municípios × 2 exercícios.

**SICONFI — MUNICÍPIOS COBERTOS:** 3 na POC.

**SICONFI — SUPORTE DAS CLASSES:** não aplicável à POC fiscal; nenhum instrumento de treino foi integrado.

**COBERTURA FISCAL CONJUNTA:** permanece 0 no treino completo.

**CONTRATOS FISCAIS PREPARADOS:** E0, E1, E2 e E3; E1 condicionado, E2/E3 bloqueados.

**TRILHA EXECUTADA:** B.

**VAZAMENTO TEMPORAL DIRETO:** não identificado nos artefatos novos; disponibilidade histórica completa permanece inconclusiva.

**RISCO DE REVISÃO:** parcial/não verificável.

**TESTES:** POC e verificações alternativas aprovadas; `pytest` indisponível; E06 verificado.

**E06 PRESERVADO:** sim.

**MATRIZ FISCAL EXPERIMENTAL APTA:** condicionada.

**PENDÊNCIAS RESTANTES:** ampliar DCA para municípios/anos do treino, validar retificações, mapear contas com cobertura completa e avaliar CAPAG numérica somente em coortes recentes.

**PRÓXIMA AÇÃO RECOMENDADA:** ampliar a POC SICONFI gradualmente aos municípios de treino, começando pelos IDs com extrato DCA 2018/2019, sem integrar resultados antes da validação contábil e temporal.
