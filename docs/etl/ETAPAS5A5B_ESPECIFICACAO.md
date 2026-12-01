# CODEX — ETAPAS 5A E 5B: RECUPERAÇÃO HISTÓRICA, ENGENHARIA TEMPORAL E INTEGRAÇÃO EXPERIMENTAL DO TSE E DAS EMENDAS PARLAMENTARES

## 1. MISSÃO

Atue como engenheiro de dados sênior, especializado em ETL de bases públicas brasileiras, integração municipal, recuperação histórica, governança de dados, validação temporal e preparação de matrizes analíticas para Machine Learning.

Estamos desenvolvendo o projeto **Índice de Risco Municipal de Execução**, inicialmente para 223 municípios da Paraíba.

O objetivo científico é investigar fatores associados à ausência de primeiro desembolso positivo em até 365 dias após a assinatura de instrumentos federais.

O projeto já possui:

- Base Transferegov consolidada e congelada para modelagem.
- Benchmark supervisionado E06 desenvolvido pela equipe de modelagem.
- Pacote fiscal CAPAG/SICONFI 4V homologado condicionalmente.
- Protocolos de integridade, versionamento e disponibilidade temporal presumida.
- Contratos de comparação em populações comuns.

A engenharia fiscal CAPAG/SICONFI foi formalmente encerrada após a Etapa 4V.

A nova fase investigará fontes complementares:

**ETAPA 5A — TSE:** resultados eleitorais municipais, ciclos eleitorais e características de continuidade ou alternância administrativa inferíveis dos resultados.

**ETAPA 5B — EMENDAS PARLAMENTARES:** exposição histórica dos municípios a emendas, documentos de despesa e eventos de execução orçamentária e financeira.

### Objetivo central

Construir dados historicamente referenciados que possam acrescentar informação aos instrumentos de treinamento, preservando as limitações temporais e sem introduzir vazamento do desfecho.

A simples existência de arquivos históricos não comprova disponibilidade point-in-time.

Não escolher variáveis, datas ou proxies para maximizar o desempenho preditivo.

**Executar primeiro a Etapa 5A, concluir seus testes e relatório, depois iniciar a Etapa 5B de forma independente.**

Uma falha específica no TSE não deverá bloquear uma investigação tecnicamente viável das emendas.

Não iniciar a integração multibase definitiva nesta execução.

---

# PARTE I — CONTEXTO E RESTRIÇÕES

## 2. AMBIENTE

Repositório:

`<repo-root>`

Worktree:

`<repo-root>`

Branch:

`feature/transferegov-historico-execucao`

Python x64:

`python`

### Referência E06

`dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/`

### Pacote fiscal consolidado 4V

`dados/analitico/pacote_fiscal_experimental/versoes/4v1a7c9e3b5d0f2e6a8c/`

Localizar os manifestos, dicionários, contratos e checkpoints dessas versões antes de iniciar.

Não presumir a existência de caminhos internos sem inspeção.

## 3. POPULAÇÃO E DESFECHO

População madura:

5.359 instrumentos.

Municípios:

223, todos da Paraíba.

Partições:

- Treino: 2008–2019, 3.711 instrumentos.
- Validação: 2020–2021, 1.023 instrumentos.
- Teste: 2022–2023, 625 instrumentos.

Censurados:

242 instrumentos, preservados separadamente.

Alvo:

`y_1_sem_desembolso_365`

Momento da previsão:

Data de assinatura do instrumento.

Distribuição original:

| Partição | Y=1 | Y=0 |
|---|---:|---:|
| Treino | 2.840 | 871 |
| Validação | 955 | 68 |
| Teste | 520 | 105 |

Não alterar essa população.

Não modificar o alvo nem recalcular seus rótulos.

Não modificar os splits.

Não incorporar os 242 censurados à população madura.

## 4. RESTRIÇÕES ABSOLUTAS

Não executar:

- Treinamento de modelos.
- Otimização de hiperparâmetros.
- Seleção de variáveis pelo desempenho sobre Y.
- Expansão territorial para outros estados.
- Alteração do E06.
- Alteração do pacote fiscal 4V.
- Alteração de arquivos de versões anteriores.
- Operações Git de commit, push, merge, rebase, reset, clean ou fetch.
- Coletas nacionais desnecessárias.
- Preenchimentos artificiais de dados ausentes.
- Integração definitiva das cinco fontes.
- Modificação dos contratos fiscais F0–F3.

A criação de novos arquivos deve ocorrer em namespaces isolados e versionados.

Não instalar dependências sem autorização.

Não expor credenciais ou informações sensíveis nos artefatos.

---

# PARTE II — CONTRATO METODOLÓGICO COMUM

## 5. CLASSIFICAÇÃO TEMPORAL

Adotar o aprendizado das Etapas 4J–4V.

Cada variável complementar deverá receber uma classificação:

**A — Historicamente comprovada**

Existe evidência verificável da disponibilidade do conteúdo específico antes da assinatura.

**B — Evidência temporal parcial**

Existe evidência de evento, divulgação ou publicação, mas não foi possível comprovar integralmente a versão histórica do conteúdo.

**C — Disponibilidade presumida**

A variável é selecionada por uma regra de disponibilidade estimada, documentada e reproduzível.

**D — Não elegível para previsão temporal**

A informação é posterior ao momento da previsão, não possui fundamentação temporal defensável ou utiliza diretamente o desfecho.

Não promover automaticamente B/C para A.

Distinguir:

1. Data de ocorrência.
2. Data de registro.
3. Data de divulgação.
4. Data de atualização.
5. Data de extração.
6. Versão histórica do conteúdo.

Uma informação que se refere a 2016, mas foi extraída em 2026, não é automaticamente PIT de 2016.

## 6. REGRAS DE INTEGRAÇÃO

Toda variável deverá possuir:

- Fonte oficial.
- Identificador da fonte.
- Município e código municipal validado.
- Período de referência.
- Data do evento, quando aplicável.
- Data comprovada ou presumida de disponibilidade.
- Regra de seleção temporal.
- Nível de evidência.
- Risco de revisão.
- Transformação aplicada.
- Hash da origem.
- Limitações conhecidas.

Separar colunas preditivas de metadados de auditoria.

Se não houver evidência suficiente, manter o campo condicionado ou não elegível.

Não escolher regras utilizando os resultados Y.

---

# PARTE III — ETAPA 5A: TSE

## 7. OBJETIVO

Recuperar dados históricos de eleições municipais da Paraíba e construir indicadores municipais referentes a eventos anteriores à assinatura dos instrumentos.

Investigar especialmente:

- Ciclos de mandato.
- Proximidade de eleições.
- Continuidade e alternância de candidatos eleitos.
- Resultados eleitorais anteriores.
- Diferenças entre eleições ordinárias e suplementares.

Não investigar infraestrutura eleitoral, sistemas de votação ou mecanismos técnicos de apuração.

A atividade consiste exclusivamente no tratamento de resultados e registros históricos públicos para análise acadêmica de administração municipal.

Não produzir avaliações normativas de partidos, candidatos ou gestores.

## 8. FONTES OFICIAIS

Portal de Dados Abertos:

https://dadosabertos.tse.jus.br/

Resultados:

https://dadosabertos.tse.jus.br/dataset/?groups=resultados

Correspondência municipal:

https://dadosabertos.tse.jus.br/dataset/codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge

Investigar conjuntos de resultados e candidaturas das eleições municipais de:

- 2004.
- 2008.
- 2012.
- 2016.
- 2020.

A eleição de 2004 é relevante para caracterizar os mandatos anteriores aos instrumentos assinados no início do treinamento.

Verificar recursos, leiautes e identificadores oficiais antes de realizar downloads.

Não presumir que os arquivos antigos possuam a mesma estrutura.

## 9. INVENTÁRIO LOCAL OBRIGATÓRIO

Antes de baixar dados:

1. Localizar arquivos TSE existentes.
2. Identificar scripts já desenvolvidos.
3. Localizar correspondências TSE–IBGE anteriores.
4. Identificar esquemas preservados nas auditorias históricas.
5. Verificar se resultados municipais completos já foram extraídos.
6. Calcular hashes dos arquivos disponíveis.
7. Medir municípios e exercícios cobertos.

Produzir:

`inventario_local_tse.csv`

Não repetir downloads íntegros.

## 10. CORRESPONDÊNCIA MUNICIPAL

Obter a tabela oficial de correspondência TSE–IBGE.

Verificar:

- Código TSE.
- Código IBGE.
- Nome do município.
- UF.
- Município ativo.
- Município não encontrado.
- Homônimos.
- Alterações cadastrais.
- Unicidade da correspondência.

O arquivo atual do TSE pode ter sido produzido depois das eleições históricas.

Portanto, sua utilização como correspondência geográfica não equivale à comprovação da disponibilidade histórica dos resultados eleitorais.

Não realizar junção apenas pelo nome do município.

Confirmar correspondência para os 223 municípios.

Se houver casos ambíguos, preservá-los em tabela de exceções.

## 11. PROVA DE CONCEITO

Começar com dados municipais de 2016 e 2020.

Recuperar:

- Identificadores municipais.
- Cargo de prefeito.
- Data da eleição.
- Turno.
- Situação do candidato.
- Resultado da totalização.
- Candidato eleito.
- Votos relevantes à apuração.
- Partido.
- Identificador estável do candidato, quando disponível.
- Informações sobre eleição suplementar, quando disponíveis.

Distinguir o candidato inicialmente eleito do gestor efetivamente em exercício.

Não inferir posse ou exercício administrativo apenas a partir dos votos.

Identificar retotalizações conhecidas.

Preservar arquivos originais e leiautes.

Se a POC for consistente, ampliar para 2004, 2008 e 2012.

Se os dados de resultados não estiverem recuperáveis, continuar com indicadores de calendário oficialmente fundamentados.

## 12. CONSTRUIR INDICADORES

### Família T0 — Calendário

Variáveis candidatas:

- `tse_ano_mandato`
- `tse_ano_eleicao_municipal`
- `tse_dias_desde_ultima_eleicao`
- `tse_dias_ate_proxima_eleicao_ordinaria_prevista`
- `tse_janela_pre_eleitoral`
- `tse_janela_pos_eleitoral`

A variável referente à próxima eleição deverá representar o calendário legalmente previsto na data da assinatura, e não conhecimento de uma eleição suplementar futura.

Definir explicitamente as janelas pré e pós-eleitorais.

### Família T1 — Resultados anteriores

Variáveis candidatas:

- `tse_alternancia_eleitoral`
- `tse_continuidade_eleito`
- `tse_reeleicao_eleito`
- `tse_margem_votos_eleicao_anterior`
- `tse_quantidade_candidaturas_prefeito`

Construir somente quando os dados sustentarem a definição.

Para margem eleitoral, utilizar o turno decisivo e uma regra de denominador explícita.

Não misturar resultados de eleições diferentes.

Não utilizar informação de eleição posterior à assinatura.

Não inferir que alternância eleitoral implica necessariamente alternância efetiva de gestão.

### Família T2 — Evidência histórica

Criar metadados de:

- Data da eleição.
- Data de divulgação identificada.
- Data presumida de disponibilidade.
- Versão do resultado.
- Risco de retotalização.
- Nível de evidência.

Metadados não devem entrar automaticamente como variáveis preditivas.

## 13. REGRAS TEMPORAIS TSE

Para cada instrumento:

1. Identificar a data de assinatura.
2. Selecionar a eleição anterior relevante.
3. Confirmar disponibilidade do resultado ou aplicar proxy documentada.
4. Impedir seleção de resultados futuros.
5. Preservar o exercício eleitoral.
6. Registrar a idade da informação.
7. Registrar o risco de revisão.

Criar cenários:

**T0:** calendário de ciclos eleitorais.

**T1:** resultados com evidência histórica suficiente.

**T2:** resultados com proxy temporal explícita.

Não criar T1 quando a evidência não existir.

Não tratar metadados atuais do catálogo como data de primeira divulgação.

## 14. INTEGRAÇÃO EXPERIMENTAL TSE

Criar matrizes:

- Transferegov + calendário eleitoral.
- Transferegov + resultados históricos elegíveis.
- Transferegov + indicadores TSE combinados.

Preservar a população completa de 5.359 instrumentos, mantendo valores ausentes onde necessário.

Não multiplicar instrumentos.

Não modificar E06.

Calcular:

- Cobertura de treinamento.
- Cobertura de validação.
- Cobertura de teste.
- Municípios.
- Cobertura por ano.
- Quantidade de valores distintos.
- Variabilidade dentro das modalidades.
- Redundância com `ano_origem`.
- Suporte de Y=0/Y=1 para diagnóstico.

Não utilizar Y para determinar quais variáveis serão criadas.

Não treinar modelos.

---

# PARTE IV — EXECUÇÃO CONDICIONAL DA ETAPA 5A

## 15. TRILHAS

### Trilha A — Resultados recuperados

Construir indicadores de calendário e resultados, integrar e auditar.

### Trilha B — Resultados parcialmente recuperados

Construir apenas os indicadores sustentados pelos dados, mantendo os demais ausentes.

### Trilha C — Resultados não recuperáveis

Preservar os indicadores de calendário viáveis, documentar impedimentos e encerrar a investigação sem insistência indefinida.

Em todas as trilhas:

- Produzir relatório.
- Produzir manifesto.
- Preservar arquivos.
- Executar testes.
- Não alterar E06/4V.

Após concluir a 5A, iniciar a 5B utilizando seus próprios artefatos e critérios.

---

# PARTE V — ETAPA 5B: EMENDAS PARLAMENTARES

## 16. OBJETIVO

Recuperar e qualificar a exposição histórica dos municípios da Paraíba a emendas parlamentares e eventos de execução orçamentária.

O objetivo é representar antecedentes de financiamento municipal observáveis ou presumidamente disponíveis antes da assinatura dos instrumentos.

Não confundir:

- Aprovação orçamentária.
- Indicação de beneficiário.
- Empenho.
- Liquidação.
- Pagamento.
- Transferência.
- Desembolso do instrumento Transferegov.

São eventos diferentes.

## 17. ESTADO ANTERIOR DO PROJETO

Investigações anteriores identificaram:

- 1.684 relações emenda–município.
- 1.115 registros município–ano.
- 446 registros de janelas históricas.
- Dados financeiros e relacionamentos associados.

Localizar arquivos, manifestos e scripts originais.

Identificar por que as relações anteriores não foram consideradas PIT comprovadas.

Não descartar os dados existentes.

Não promover suas evidências temporais automaticamente.

## 18. FONTES OFICIAIS

Portal da Transparência:

https://portaldatransparencia.gov.br/download-de-dados/

Emendas parlamentares:

https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares

Emendas por documentos de despesa:

https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares-documentos/

Documentos de despesa:

https://portaldatransparencia.gov.br/download-de-dados/despesas/

API oficial:

https://api.portaldatransparencia.gov.br/

Operações documentadas:

`GET /api-de-dados/emendas`

`GET /api-de-dados/emendas/documentos/{codigo}`

Verificar os parâmetros atuais na documentação oficial antes de utilizar.

Investigar disponibilidade histórica de arquivos anteriores a 2013, sem presumir que possuam a mesma granularidade ou as mesmas relações de emendas.

Não utilizar endpoints inventados.

Não contornar autenticação ou limites oficiais.

## 19. INVENTÁRIO E REAPROVEITAMENTO

Auditar:

- Emendas.
- Relações com municípios.
- Documentos financeiros.
- Pagamentos.
- Instrumentos associados.
- Anos.
- Datas disponíveis.
- Chaves de relacionamento.
- Duplicidades.
- Hashes.

Produzir:

`inventario_emendas_existentes.csv`

`reconciliacao_relacoes_anteriores.csv`

Verificar quantas das 1.684 relações anteriores possuem associação territorial demonstrável.

Não assumir que todos os relacionamentos anteriores estão corretos.

## 20. PROVA DE CONCEITO

Selecionar uma pequena amostra de registros existentes, contendo:

- Emendas com identificação explícita de município.
- Emendas relacionadas a instrumentos.
- Documentos de empenho.
- Documentos de pagamento.
- Associações territoriais ambíguas.
- Eventos anteriores e posteriores à assinatura.

Consultar as fontes oficiais quando necessário para verificar:

1. Identificador da emenda.
2. Exercício.
3. Documento.
4. Data do evento.
5. Município beneficiário.
6. Localidade de aplicação.
7. Favorecido financeiro.
8. Instrumento associado.
9. Valor.
10. Possibilidade de revisão posterior.

Confirmar as chaves antes de ampliar a extração.

## 21. REGRAS DE ASSOCIAÇÃO TERRITORIAL

Distinguir:

**R1 — Localidade de aplicação municipal explícita.**

**R2 — Município associado por instrumento com relação verificável.**

**R3 — Município inferido apenas pelo favorecido.**

**R4 — Destinação estadual, regional, múltipla ou ambígua.**

Priorizar R1.

R2 poderá ser utilizado em experimento condicionado, com regra auditável.

R3 não deverá ser convertido automaticamente em destinação municipal.

R4 deverá permanecer separado.

Não distribuir o valor integral de uma emenda entre diversos municípios quando não houver rateio documentado.

Não somar o mesmo documento duas vezes por aparecer em diferentes relacionamentos.

Registrar a origem de cada vínculo.

## 22. CONSTRUIR TABELA DE EVENTOS

Criar uma estrutura normalizada contendo:

- ID da emenda.
- Exercício orçamentário.
- Tipo de emenda.
- Identificador do documento.
- Tipo de evento.
- Data do evento.
- Data de divulgação comprovada, quando disponível.
- Data presumida de disponibilidade.
- Valor.
- Município.
- Código IBGE.
- Tipo de vínculo territorial.
- Instrumento relacionado.
- Fonte.
- Hash.
- Evidência temporal.
- Risco de revisão.

Distinguir registros originais de agregações derivadas.

Para eventos financeiros, verificar:

- Empenhos.
- Liquidações.
- Pagamentos.
- Anulações.
- Cancelamentos.
- Estornos.
- Ajustes.

Não tratar valores brutos como valores líquidos sem verificar a semântica contábil.

## 23. PREVENÇÃO DE VAZAMENTO

Este requisito é crítico.

O modelo tenta prever se um instrumento terá primeiro desembolso positivo nos 365 dias posteriores à assinatura.

É proibido utilizar:

- Pagamento posterior à assinatura do próprio instrumento.
- Desembolso futuro desse instrumento.
- Situação de execução atualizada depois da assinatura.
- Valor financeiro consolidado posteriormente sem seleção temporal.
- Variável construída diretamente a partir do desfecho.
- Agregação município–ano contendo eventos posteriores à data de previsão.

Para cada instrumento:

1. Identificar assinatura.
2. Determinar janela histórica.
3. Selecionar somente eventos anteriores à data permitida.
4. Aplicar disponibilidade comprovada ou proxy.
5. Excluir eventos futuros.
6. Registrar as exclusões.
7. Verificar se o próprio instrumento foi indevidamente incorporado ao agregado.

Utilizar testes específicos com exemplos sintéticos de vazamento.

Não permitir que um pagamento realizado depois da assinatura apareça como preditor histórico.

## 24. VARIÁVEIS CANDIDATAS

Construir, conforme a evidência:

### Quantidade histórica

- `emendas_qtd_12m`
- `emendas_qtd_24m`
- `emendas_qtd_36m`
- `emendas_qtd_48m`

### Execução orçamentária

- `emendas_valor_empenhado_12m`
- `emendas_valor_empenhado_24m`
- `emendas_valor_liquidado_24m`
- `emendas_valor_pago_12m`
- `emendas_valor_pago_24m`

### Características históricas

- `emendas_qtd_tipos_24m`
- `emendas_qtd_instrumentos_distintos_24m`
- `emendas_dias_desde_ultimo_evento`

As definições deverão identificar se o agregado representa eventos financeiros, emendas únicas ou instrumentos distintos.

Não aplicar todas as variáveis automaticamente.

Não converter dados desconhecidos em zero.

Não utilizar um único evento de pagamento para contar indevidamente várias emendas.

## 25. CENÁRIOS TEMPORAIS DAS EMENDAS

Criar:

**E0 — Eventos com disponibilidade historicamente comprovada.**

**E1 — Eventos com proxy de disponibilidade conservadora.**

**E2 — Eventos com proxy de disponibilidade alternativa fundamentada.**

**E3 — Dados retrospectivos sem comprovação de disponibilidade à época.**

E3 deverá ser segregado da matriz elegível para uma interpretação temporal.

Se não houver fundamento suficiente para E1/E2, não criar datas sintéticas.

Não aplicar automaticamente a mesma defasagem a empenho, liquidação e pagamento.

Não selecionar uma proxy porque melhora a distribuição de Y.

## 26. INTEGRAÇÃO EXPERIMENTAL EMENDAS

Construir matrizes independentes por cenário válido.

Preservar:

- 5.359 instrumentos.
- IDs.
- Município.
- Datas de assinatura.
- Alvo.
- Partições.
- Preditores Transferegov.
- Censura.

Medir:

- Cobertura por indicador.
- Cobertura por exercício.
- Cobertura por município.
- Cobertura por partição.
- Classes.
- Variação no treinamento.
- Relações R1/R2/R3/R4.
- Registros excluídos por data.
- Registros excluídos por ambiguidade territorial.

Não integrar CAPAG/SICONFI automaticamente.

Não treinar modelos.

---

# PARTE VI — EXECUÇÃO CONDICIONAL DAS EMENDAS

## 27. TRILHAS

### Trilha A — Eventos e municípios verificáveis

Construir indicadores, aplicar janelas, integrar e auditar.

### Trilha B — Relações territoriais parciais

Integrar apenas eventos e municípios com vínculo suficiente.

Preservar separadamente relações inferidas ou ambíguas.

### Trilha C — Datas históricas insuficientes

Preparar análise retrospectiva condicionada, sem promover os dados a PIT.

### Trilha D — Dados insuficientes ou incompatíveis

Preservar os achados, identificar o bloqueio e encerrar sem inventar valores.

Não repetir indefinidamente consultas sem nova evidência.

---

# PARTE VII — COMPARAÇÃO DAS NOVAS FONTES

## 28. COBERTURA INCREMENTAL

Depois de concluir as duas frentes, produzir um diagnóstico conjunto de cobertura, sem construir ainda a matriz multibase definitiva.

Referências:

- Transferegov E06.
- CAPAG/SICONFI 4V.
- TSE 5A.
- Emendas 5B.

Investigar:

1. Instrumentos que recebem variáveis TSE.
2. Instrumentos que recebem variáveis de emendas.
3. Instrumentos que recebem ambas.
4. Instrumentos que já tinham CAPAG/SICONFI e recebem informação adicional.
5. Instrumentos que não tinham informação fiscal e passam a ter informação TSE ou emendas.
6. Sobreposição por ano e município.
7. Cobertura do treinamento anterior a 2018.
8. Variabilidade dentro das modalidades.
9. Redundância aparente entre variáveis.

Produzir:

| Fonte | Treino com dados | Validação | Teste | Municípios | Evidência temporal |
|---|---:|---:|---:|---:|---|
| Transferegov | 3.711 | 1.023 | 625 | 223 | Contrato E06 |
| CAPAG | Apurar conforme 4V | Apurar | Apurar | Apurar | Parcial |
| SICONFI | Apurar conforme 4V | Apurar | Apurar | Apurar | Parcial |
| TSE | Apurar | Apurar | Apurar | Apurar | A/B/C/D |
| Emendas | Apurar | Apurar | Apurar | Apurar | A/B/C/D |

Não interpretar cobertura maior como melhora preditiva demonstrada.

Não modificar as estatísticas publicadas do pacote 4V.

## 29. PREPARAÇÃO DOS CONTRATOS

Definir referências para futuros contratos:

**G0:** Transferegov.

**G1:** Transferegov + TSE.

**G2:** Transferegov + emendas.

**G3:** Transferegov + TSE + emendas.

Esses contratos serão experimentais e independentes dos F0–F3 já existentes.

Preparar:

- IDs.
- Preditores.
- Evidência temporal.
- Cobertura.
- Partições.
- Regras de tratamento de ausência.
- Populações comuns para comparação futura.

Não executar treinamento nem criar uma integração fiscal definitiva nesta etapa.

---

# PARTE VIII — TESTES

## 30. VERIFICAÇÕES OBRIGATÓRIAS

Executar testes para:

### TSE

1. Integridade dos arquivos.
2. Correspondência TSE–IBGE.
3. Cobertura dos 223 municípios.
4. Identificação correta de eleições municipais.
5. Seleção do cargo de prefeito.
6. Turnos.
7. Eleições suplementares.
8. Identificação do eleito quando demonstrável.
9. Regras de continuidade e alternância.
10. Exclusão de resultados futuros.
11. Datas e proxies temporais.
12. Preservação de nulos.

### Emendas

13. Integridade documental.
14. Identificadores de emenda.
15. Relações territoriais.
16. Eventos financeiros.
17. Valores e unidades.
18. Cancelamentos e estornos.
19. Ausência de dupla contagem.
20. Janelas históricas.
21. Exclusão de pagamentos futuros.
22. Exclusão de vazamento do próprio instrumento.
23. Tratamento de ausências.
24. Disponibilidade temporal.

### Integração

25. Cardinalidade de 5.359.
26. IDs únicos.
27. Município válido.
28. Alvo preservado.
29. Splits preservados.
30. Censura preservada.
31. Cobertura por classe.
32. Hashes e reprodutibilidade.
33. E06 preservado.
34. Pacote fiscal 4V preservado.
35. Comparações de população comum.

Verificar disponibilidade de `pytest`.

Se indisponível, executar verificações alternativas reproduzíveis.

Não declarar uma suíte aprovada se ela não foi executada.

---

# PARTE IX — ENTREGÁVEIS

## 31. NAMESPACE 5A

Criar:

`dados/analitico/tse_historico_municipal/versoes/<versao>/`

Produzir, conforme evidências disponíveis:

- Inventário de fontes.
- Correspondência TSE–IBGE.
- Dados eleitorais históricos normalizados.
- Calendário municipal.
- Indicadores temporais.
- Regras de seleção.
- Matriz experimental.
- Cobertura por partição.
- Dicionário.
- Testes.
- Manifesto.
- Checksums.

Relatórios:

`RELATORIO_ETAPA5A_TSE_HISTORICO_MUNICIPAL.md`

`CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5A.md`

## 32. NAMESPACE 5B

Criar:

`dados/analitico/emendas_historicas_municipais/versoes/<versao>/`

Produzir:

- Inventário de fontes.
- Reconciliação das 1.684 relações anteriores.
- Tabela de emendas.
- Relações territoriais.
- Documentos e eventos financeiros.
- Janelas temporais.
- Indicadores históricos.
- Matrizes experimentais.
- Cobertura.
- Dicionário.
- Testes.
- Manifesto.
- Checksums.

Relatórios:

`RELATORIO_ETAPA5B_EMENDAS_HISTORICAS.md`

`CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5B.md`

## 33. RELATÓRIO CONJUNTO

Criar:

`RELATORIO_ETAPA5AB_DIAGNOSTICO_COMPLEMENTARIDADE.md`

Esse relatório deve conter apenas análise comparativa das fontes e referências verificáveis aos artefatos de 5A e 5B.

Não modificar as matrizes fiscais 4V.

Não criar matriz multibase definitiva.

---

# PARTE X — RESULTADO FINAL OBRIGATÓRIO

## 34. ETAPA 5A

Informar:

**ELEIÇÕES RECUPERADAS:** lista de anos.

**MUNICÍPIOS TSE IDENTIFICADOS:** quantidade.

**CORRESPONDÊNCIA TSE–IBGE:** completa / parcial / bloqueada.

**INDICADORES DE CALENDÁRIO:** nomes e quantidade.

**INDICADORES DE RESULTADOS:** nomes e quantidade.

**ELEIÇÕES SUPLEMENTARES:** tratamento adotado.

**RISCO DE RETOTALIZAÇÃO:** documentado / parcial / indeterminado.

**COBERTURA TREINO:** quantidade.

**COBERTURA VALIDAÇÃO:** quantidade.

**COBERTURA TESTE:** quantidade.

**EVIDÊNCIA TEMPORAL:** A/B/C/D por variável.

**TRILHA EXECUTADA:** A/B/C.

## 35. ETAPA 5B

Informar:

**RELAÇÕES ANTERIORES LOCALIZADAS:** quantidade.

**RELAÇÕES TERRITORIAIS VALIDADAS:** quantidade por R1/R2/R3/R4.

**EMENDAS RECUPERADAS:** quantidade.

**DOCUMENTOS FINANCEIROS:** quantidade.

**PERÍODOS HISTÓRICOS DISPONÍVEIS:** anos.

**INDICADORES CRIADOS:** nomes e quantidade.

**EVENTOS FUTUROS EXCLUÍDOS:** quantidade.

**COBERTURA TREINO:** quantidade.

**COBERTURA VALIDAÇÃO:** quantidade.

**COBERTURA TESTE:** quantidade.

**EVIDÊNCIA TEMPORAL:** A/B/C/D por variável.

**TRILHA EXECUTADA:** A/B/C/D.

## 36. FECHAMENTO CONJUNTO

**INSTRUMENTOS COM NOVA INFORMAÇÃO:** quantidade por fonte.

**COBERTURA INCREMENTAL SOBRE O PACOTE FISCAL 4V:** quantidade por partição.

**VARIÁVEIS COM VARIAÇÃO NO TREINAMENTO:** lista.

**CONTRATOS G0–G3:** preparado / condicionado / bloqueado.

**E06 PRESERVADO:** sim / não.

**PACOTE 4V PRESERVADO:** sim / não.

**TESTES:** aprovados, falhos e não executados.

**NOVAS COLETAS:** origem, quantidade e justificativa.

**TREINAMENTO REALIZADO:** não.

**EXPANSÃO TERRITORIAL:** não.

**OPERAÇÕES GIT:** não.

**PRONTO PARA ETAPA 5C:** sim / condicionado / não.

**PENDÊNCIAS REMANESCENTES:** causas precisas.

**PRÓXIMA AÇÃO RECOMENDADA:** decisão técnica específica.

---

## 37. REGRAS DE EXECUÇÃO E ENCERRAMENTO

1. Executar a Etapa 5A primeiro.
2. Auditar seus resultados.
3. Preservar os artefatos 5A.
4. Iniciar a Etapa 5B independentemente da cobertura obtida no TSE, desde que não exista bloqueio técnico comum.
5. Executar os testes 5B.
6. Produzir o relatório de complementaridade.
7. Não iniciar automaticamente a Etapa 5C.
8. Não executar treinamento.
9. Não modificar versões anteriores.
10. Não executar operações Git.

Se a execução for interrompida por limitação técnica externa, preservar os resultados parciais e gerar um checkpoint reproduzível. Não classificar coleta não executada como concluída.

**Objetivo final: entregar duas novas fontes municipais experimentalmente qualificadas, com engenharia temporal documentada e contratos independentes, preparando a futura integração multibase sem comprometer a validade científica do projeto.**
