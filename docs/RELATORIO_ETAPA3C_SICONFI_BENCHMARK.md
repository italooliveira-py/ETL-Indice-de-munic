# Relatório — Etapa 3C: recuperação temporal do SICONFI

## 1. Viabilidade da fonte

A documentação oficial confirma o endpoint `/extrato_entregas`, com limite de uma requisição por segundo. Os parâmetros reais são `id_ente` e `an_referencia`. O schema observado contém `exercicio`, `cod_ibge`, `entregavel`, `periodo`, `periodicidade`, `status_relatorio`, `data_status`, `forma_envio` e `tipo_relatorio`.

O catálogo oficial descreve `data_status` como data de homologação/retificação para relatórios ou data de entrega para matrizes. A consulta pública de histórico também mostra que a data de homologação só está disponível para declarações homologadas. Isso comprova um marco administrativo de disponibilidade da declaração, mas não prova que os valores atualmente usados sejam os valores daquela versão.

## 2. Prova de conceito

Foram coletadas quatro respostas oficiais, sem coleta massiva:

- Água Branca, 2020 e 2023: 39 itens em cada resposta, com DCA, RGF e retificações.
- Boqueirão, 2024: 39 itens, com DCA, RGF e retificação.
- Paulista, 2024: 38 itens, sem DCA na resposta amostral e com RGF.

Os JSON originais, URLs, tamanhos e SHA-256 estão em `dados/bruto/siconfi_temporal_poc/originais/`.

## 3. Evidência A/B/C

O extrato local oficial consolidado da Paraíba contém 5.196 registros de 2020–2025. Para cada instrumento, foram consideradas somente declarações com `data_status <= data_previsao`.

- Nível A: 0 instrumentos. Não há snapshot do valor fiscal e da versão histórica vinculado ao corte.
- Nível B: 1.881 instrumentos. Há DCA ou RGF homologado/retificado antes do corte, mas os valores usados no índice não estão versionados junto à declaração histórica.
- Nível C: 3.720 instrumentos. Não foi localizada declaração elegível antes do corte.

Nível B não foi convertido em A.

## 4. Correspondência com o Índice Fiscal

Os módulos existentes de DCA e RGF foram preservados. A documentação local registra que a DCA reconcilia a receita líquida com a coleta legada e que o RGF valida contas, razão publicada, periodicidade e datas de envio/retificação. Isso é evidência de correspondência de transformação, não de reconstrução point-in-time dos valores históricos usados no Índice Fiscal.

Consequentemente, o Índice Fiscal continua fora do benchmark estritamente temporal. Nenhum valor publicado foi alterado e nenhum dado posterior foi imputado.

## 5. CAPAG e Transferegov

Os 720 instrumentos maduros com CAPAG temporalmente disponível permanecem válidos. Eles abrangem 204 municípios, com 595 casos `Y=1` e 125 casos `Y=0`.

O histórico Transferegov permanece validado: 3.711 maduros, 2.840 `Y=1`, 871 `Y=0`, sem eventos futuros ou do próprio instrumento nos preditores.

## 6. Matrizes preparadas

- M0: 3.711 instrumentos maduros, sem variáveis fiscais.
- M1: 3.711 instrumentos maduros, com controles/histórico admissíveis.
- M2: 720 instrumentos maduros com CAPAG point-in-time.
- M3: 0 instrumentos; nenhum componente SICONFI atingiu nível A.
- M4: 0 instrumentos; Índice Fiscal histórico não reconstruído em nível A.
- M5: 0 instrumentos; combinação fiscal completa sem cobertura comprovada.

As matrizes foram geradas separadamente, sem amostragem artificial, preenchimento de nulos com zero ou treinamento.

## 7. Diagnóstico temporal

M0/M1 possuem 223 municípios e as duas classes do desfecho. M2 possui 204 municípios e 595/125 nas classes. A divisão cronológica permanece condicionada ao embargo de 365 dias. M0/M1 e M2 podem ser usados em benchmark restrito somente após aprovação do desenho; M3–M5 estão bloqueados.

## 8. Testes

Foram adicionados testes para schema/evidência A-B-C e exigência de nível A nas matrizes fiscais. Os testes novos passaram. As regressões DCA/RGF e da reconciliação temporal devem ser executadas com Python x64. Erros históricos E05 permanecem separados.

## 9. Pendências

- **P0:** nenhuma alteração destrutiva, publicação ou treinamento.
- **P1:** recuperar snapshots históricos dos valores DCA/RGF, caso o SICONFI permita baixar versões vinculadas à linha do tempo.
- **P1:** aprovar benchmark restrito M0/M1 ou M2 enquanto M3–M5 permanecem bloqueados.
- **P2:** avaliação incremental posterior de PNCP/TSE e sensibilidade com emendas.

## 10. Checkpoint

Namespace: `dados/analitico/siconfi_temporal/versoes/3c7a1e2b4d6f8a9c0e12/`.

Inclui auditoria por instrumento, matriz A/B/C, prova de conceito, matrizes M0–M5, diagnósticos, dicionário, proveniência e manifesto com hashes.

**SICONFI HISTÓRICO RECUPERÁVEL:** PARCIAL

**VALORES FISCAIS HISTÓRICOS COMPROVADOS:** 0 instrumentos; 0,00%.

**ÍNDICE FISCAL POINT-IN-TIME:** BLOQUEADO

**CAPAG ENTRE INSTRUMENTOS MADUROS:** 720/3.711 (19,40%).

**HISTÓRICO TRANSFEREGOV:** VALIDADO

**MATRIZES DE BENCHMARK PREPARADAS:** M0, M1 e M2; M3, M4 e M5 vazias/bloqueadas.

**VALIDAÇÃO TEMPORAL VIÁVEL:** CONDICIONADA

**PRONTO PARA BENCHMARK RESTRITO:** CONDICIONADO

**PRÓXIMA AÇÃO RECOMENDADA:** aprovar M0/M1 ou M2 para benchmark restrito, ou autorizar investigação adicional de snapshots históricos de valores DCA/RGF antes da modelagem.
