# CODEX — ETAPA 4T: AUDITORIA DE DISPONIBILIDADE HISTÓRICA, RETIFICAÇÕES E RECALIBRAÇÃO CONDICIONAL DAS DEFASAGENS CAPAG/SICONFI

## 1. MISSÃO

Atue como engenheiro de dados sênior, especialista em dados fiscais municipais, versionamento de demonstrativos públicos, SICONFI, CAPAG, inferência temporal e prevenção de vazamento de informações em Machine Learning.

Estamos desenvolvendo o Índice de Risco Municipal de Execução, com população inicial de 223 municípios da Paraíba.

As Etapas 4O-F a 4S.1 recuperaram e qualificaram dados fiscais históricos, corrigindo problemas de extração e inconsistências nos diagnósticos de cobertura.

Agora precisamos avançar na principal limitação remanescente: **a disponibilidade temporal efetiva dos valores fiscais e o risco de retificações posteriores**.

Sua missão é investigar, com evidências documentais e técnicas, quando cada informação poderia ter sido conhecida e se a versão atual do valor pode diferir da versão disponível na data de assinatura dos instrumentos.

### Objetivos

1. Auditar os campos temporais utilizados nas proxies S1/S2/S3.
2. Recuperar evidências de homologação, retificação e publicação de declarações SICONFI.
3. Investigar a existência e acessibilidade de versões históricas dos valores fiscais.
4. Identificar edições, publicações e revisões históricas CAPAG.
5. Medir o impacto das regras de disponibilidade sobre a cobertura do treinamento.
6. Recalibrar defasagens somente quando houver evidência suficiente.
7. Preparar novos contratos experimentais condicionados, se justificável.
8. Identificar precisamente as limitações que permanecerem.

**Não treinar modelos. Não ampliar para outros estados. Não realizar coleta fiscal massiva. Não modificar E06 ou artefatos anteriores. Não executar operações Git.**

---

## 2. CONTEXTO DO PROJETO

Repositório:

`<repo-root>`

Worktree:

`<repo-root>`

Python x64:

`python`

Pacote E06:

`dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/`

Etapa 4S:

`dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c/`

Reconciliação 4S.1:

`dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c/`

Consultar também os relatórios, contratos e artefatos de 4J, 4K, 4L, 4M, 4N, 4O-F, 4P, 4Q e 4R.

### População congelada

- 5.359 instrumentos maduros.
- 223 municípios da Paraíba.
- Treino: 3.711, assinados em 2008–2019.
- Validação: 1.023, assinados em 2020–2021.
- Teste: 625, assinados em 2022–2023.
- Censurados: 242, separados.

Alvo:

`y_1_sem_desembolso_365`

Momento da previsão:

Data de assinatura do instrumento.

Não alterar IDs, rótulos, partições ou a população original.

---

## 3. REFERÊNCIA QUANTITATIVA OBRIGATÓRIA

A Etapa 4S.1 corrigiu os relatórios anteriores.

Contagens válidas no treinamento:

| Cenário | Algum indicador SICONFI | Cinco indicadores SICONFI | CAPAG + SICONFI |
|---|---:|---:|---:|
| S1 | 1.574 | 273 | 718 |
| S2 | 1.574 | 273 | 718 |
| S3 | 1.554 | 273 | 718 |

As contagens de CAPAG + SICONFI não devem ser confundidas com disponibilidade simultânea dos cinco indicadores contábeis.

A Etapa 4S.1 comprovou:

- Erro anterior localizado em agregação/relatório.
- Matrizes 4S preservadas.
- Valores materiais inalterados.
- E06 íntegro.
- Identidades de cobertura consistentes.

Adotar exclusivamente essas contagens como referência para a Etapa 4T.

Recalculá-las diretamente das matrizes antes de produzir novas comparações.

---

# PARTE I — AUDITORIA DAS DATAS DO SICONFI

## 4. RECONSTRUIR A SEMÂNTICA TEMPORAL

Investigar os seguintes conceitos separadamente:

1. Fim do período contábil.
2. Data de envio.
3. Data de primeira homologação.
4. Data de retificação.
5. Data da última situação registrada.
6. Data de divulgação pública.
7. Data de extração atual.
8. Data de disponibilidade do conteúdo específico de uma versão.

Não considerar essas datas intercambiáveis.

### Fonte oficial

Documentação da API:

https://apidatalake.tesouro.gov.br/docs/siconfi/

Histórico das Declarações:

https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf

Manual:

https://manualsiconfi.tesouro.gov.br/

O endpoint `/extrato_entregas` fornece informações sobre relatórios homologados e retificados.

Inspecionar sua estrutura real, sua documentação e seus campos antes de utilizá-lo.

Não presumir que `data_status` represente primeira homologação ou primeira publicação.

### Entrega

Criar um dicionário contendo:

- Campo.
- Fonte.
- Definição documental.
- Significado temporal.
- Limitações.
- Grau de evidência.
- Possível uso no ETL.

---

## 5. HISTÓRICO DAS DECLARAÇÕES

Investigar se a consulta pública permite obter:

- Primeira homologação.
- Homologações posteriores.
- Retificações.
- Datas das alterações.
- Situação da declaração.
- Versões documentais.
- Arquivos históricos de cada versão.

Começar com uma amostra dirigida dos municípios já presentes na pesquisa.

Selecionar casos com:

- DCA de 2015.
- DCA de 2016.
- DCA de 2017.
- DCA de 2018.
- Datas de status aparentemente tardias.
- Potenciais retificações.
- Indicadores presentes e ausentes.

Não executar scraping massivo.

Se a consulta exigir interface web ou sessão e não houver acesso automatizado suportado, registrar a limitação. Não contornar autenticação ou controles de acesso.

### Pergunta central

É possível identificar quando uma declaração foi homologada pela primeira vez, distinguindo essa data de sua última retificação?

Se sim, preservar a evidência.

Se não, não inventar a primeira data a partir do registro atual.

---

## 6. RECUPERAÇÃO DE VERSÕES HISTÓRICAS

Verificar se é possível acessar duas ou mais versões da mesma declaração.

Para cada caso recuperável:

- Código municipal.
- Exercício.
- Demonstrativo.
- Identificador da declaração.
- Data da primeira homologação.
- Datas de retificação.
- Data de cada versão.
- Arquivo original.
- Hash de cada arquivo.
- Rubricas.
- Valores dos indicadores.

Comparar valores entre versões.

Distinguir:

- Retificação sem mudança nos cinco indicadores.
- Retificação com mudança.
- Mudança de layout.
- Mudança de rubrica.
- Mudança de valor.
- Versão original indisponível.

### Regra fundamental

A existência de uma retificação não comprova que os cinco valores foram alterados.

Da mesma forma, a ausência de registro de retificação na extração atual não comprova estabilidade histórica.

Não classificar o valor atual como historicamente comprovado sem evidência da versão correspondente.

---

# PARTE II — AUDITORIA TEMPORAL CAPAG

## 7. IDENTIFICAR AS EDIÇÕES OFICIAIS

Fonte:

https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag

Consultar também:

https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios

Verificar edições disponíveis, recursos, metadados e versões.

A documentação oficial registra diferenças relevantes entre:

- Ano da edição.
- Ano-base dos indicadores.
- Data de geração do arquivo.
- Data de referência SICONFI.
- Data de publicação.
- Revisões posteriores.

Existem casos conhecidos de revisão da edição 2022 e ajustes metodológicos na edição 2023.

Não presumir que uma edição possui sempre um único ano-base ou uma única versão.

---

## 8. RECONSTRUIR UMA LINHA DO TEMPO CAPAG

Para cada arquivo disponível:

- Identificador oficial do recurso.
- Nome da edição.
- Ano da edição.
- Ano-base.
- Data de geração.
- Data de publicação informada.
- Data de atualização.
- Data de referência SICONFI.
- Natureza de revisão, quando indicada.
- Metodologia aplicável.
- Hash.
- Municípios presentes.
- Indicadores disponíveis.

Diferenciar claramente datas declaradas no conteúdo, metadados do catálogo e evidências independentes de publicação.

Uma data descrita no nome do arquivo não deve ser automaticamente tratada como data comprovada da primeira disponibilização pública.

### Atenção

A CAPAG de um exercício pode utilizar dados fiscais de anos-base diferentes entre municípios, conforme a edição.

Não selecionar indicadores utilizando apenas o ano do nome do arquivo.

---

## 9. INVESTIGAR MUDANÇAS ENTRE EDIÇÕES

Quando houver versões comparáveis:

Identificar:

- Municípios com mudança de classificação.
- Municípios com mudança de componentes.
- Alterações de nota geral.
- Mudanças no ano-base.
- Mudanças metodológicas.
- Diferenças de cobertura.
- Municípios excluídos ou reincluídos.

Não atribuir toda diferença a retificação contábil: a própria metodologia CAPAG pode ter mudado.

Separar:

**Mudança de conteúdo.**

**Mudança de referência temporal.**

**Mudança de metodologia.**

**Diferença de universo de municípios.**

Preservar as edições originais e suas respectivas datas.

---

# PARTE III — AUDITORIA DAS DEFASAGENS

## 10. REVISAR A CALIBRAÇÃO 4K

A Etapa 4K estimou atrasos a partir de:

`data_status - fim_periodo`

Estatísticas anteriores:

### DCA

- Mediana: 120 dias.
- P75: 123 dias.
- P90: 150 dias.
- P95: 207 dias.

### RGF

- Mediana: 29 dias.
- P75: 37 dias.
- P90: 114 dias.
- P95: 144 dias.

Essas estatísticas não devem ser reinterpretadas como datas comprovadas de primeira publicação.

Reproduzir os cálculos originais antes de qualquer revisão.

Verificar:

- Universo de municípios.
- Exercícios.
- Tipo de declaração.
- Duplicidades.
- Retificações.
- Datas inválidas.
- Status utilizado.
- Registros tardios.
- Distribuição dos atrasos por exercício.

Não introduzir novas defasagens apenas para aumentar a cobertura.

---

## 11. CALIBRAÇÃO COM EVIDÊNCIA MAIS FORTE

Caso sejam recuperadas datas de primeira homologação:

Calcular separadamente:

- Fim do período até primeira homologação.
- Fim do período até última retificação.
- Primeira homologação até retificação.
- Data de homologação até publicação, somente se esta última estiver documentada.

Comparar essas distribuições com os atrasos utilizados na Etapa 4K.

Produzir análises por:

- Exercício.
- Demonstrativo.
- Município.
- Disponibilidade de retificação.
- Cobertura de valores.
- Qualidade da evidência temporal.

Não misturar períodos de exercícios diferentes sem analisar heterogeneidade.

Não estimar uma defasagem específica por município quando não houver observações suficientes.

Não utilizar os rótulos Y para calibrar defasagens.

### Resultado esperado

Determinar se as proxies originais são:

- Compatíveis com as evidências recuperadas.
- Excessivamente conservadoras em determinadas situações.
- Potencialmente otimistas.
- Indeterminadas por insuficiência de evidências.

Uma redução de defasagem não é obrigatória nem, isoladamente, um sinal de melhora.

---

# PARTE IV — CENÁRIOS EXPERIMENTAIS

## 12. PRESERVAR S1/S2/S3

As regras originais devem permanecer disponíveis e reproduzíveis.

Não sobrescrever as matrizes 4S.

Se houver justificativa para novas regras, criar um grupo experimental separado, por exemplo:

- T0 — S1/S2/S3 originais.
- T1 — Disponibilidade baseada em primeira homologação documentada.
- T2 — Disponibilidade baseada em publicação comprovada.
- T3 — Proxy recalibrada com evidências mais fortes.

Criar somente cenários sustentados pelos dados.

Não gerar T1 ou T2 fictícios na ausência das respectivas datas.

Não promover um cenário baseado em homologação à categoria de publicação comprovada.

### Dois eixos independentes

Separar a análise em:

**Eixo A — Quando a informação esteve disponível.**

**Eixo B — Qual versão do valor estava disponível.**

Um indicador pode possuir data de primeira homologação conhecida, mas não ter seu valor histórico original recuperado.

Nesse caso, a disponibilidade do evento pode estar demonstrada, mas a estabilidade do valor permanece condicionada.

---

## 13. MEDIR IMPACTO NAS MATRIZES

Para cada cenário temporal válido, calcular:

- Instrumentos com algum SICONFI.
- Instrumentos com os cinco indicadores.
- Instrumentos com CAPAG.
- Interseção CAPAG/SICONFI.
- Instrumentos que ganham elegibilidade.
- Instrumentos que perdem elegibilidade.
- Alteração do exercício fiscal selecionado.
- Alteração dos valores selecionados.
- Idade dos indicadores.
- Cobertura por ano de assinatura.
- Cobertura por partição.
- Distribuição de Y=0 e Y=1.
- Quantidade de municípios.

Distinguir:

**Ganho de cobertura.**

**Mudança de valor.**

**Mudança de período de referência.**

**Mudança na classificação de evidência.**

Essas dimensões não devem ser agregadas em uma única medida.

### Controle obrigatório

Qualquer regra recalibrada deve ser aplicada de maneira reproduzível, sem depender da classe do instrumento.

Não usar validação e teste para escolher uma defasagem que produza melhor previsão.

---

# PARTE V — INVESTIGAÇÃO TERRITORIAL AUXILIAR

## 14. NÃO EXPANDIR A POPULAÇÃO

Manter os 223 municípios da Paraíba.

Não reconstruir instrumentos de outros estados.

Não recuperar rótulos de novas populações.

Não criar matrizes interestaduais.

### Diagnóstico permitido

Investigar se os metadados públicos disponíveis já permitem comparar distribuições de atraso entre a Paraíba e outros estados, sem nova coleta extensa.

Se isso exigir dados adicionais, elaborar apenas uma proposta de amostragem externa.

Informar:

- Qual hipótese a comparação territorial verificaria.
- Que campos seriam necessários.
- Quantidade mínima justificável de consultas.
- Como municípios seriam selecionados sem usar Y.
- Por que os dados paraibanos seriam insuficientes.

Não executar essa coleta nesta etapa.

A investigação territorial é auxiliar. Não pode bloquear a conclusão da auditoria temporal da Paraíba.

---

# PARTE VI — DECISÃO CONDICIONAL

## 15. TRILHA A — VERSÕES HISTÓRICAS E DATAS RECUPERADAS

Se houver evidência de primeira disponibilização e valores históricos:

1. Reconstruir a linha do tempo.
2. Comparar versões.
3. Recalcular atrasos.
4. Preparar cenários de disponibilidade demonstrada.
5. Medir cobertura.
6. Verificar possíveis revisões.
7. Produzir contratos experimentais revisados.

Não treinar modelos.

## 16. TRILHA B — DATAS RECUPERADAS, MAS VALORES HISTÓRICOS NÃO

Se a primeira homologação for conhecida, mas a versão original não estiver disponível:

1. Preservar os eventos documentados.
2. Recalcular a distribuição de atrasos de homologação.
3. Manter os valores atuais como retrospectivos ou condicionados.
4. Construir análises de sensibilidade.
5. Não declarar o conteúdo historicamente comprovado.
6. Documentar como obter as versões originais.

## 17. TRILHA C — HISTÓRICO PARCIAL

Se apenas parte das datas ou versões for recuperada:

1. Preservar os dados confirmados.
2. Identificar a representatividade da amostra.
3. Separar cenários por nível de evidência.
4. Não generalizar automaticamente para todos os municípios ou exercícios.
5. Manter as proxies anteriores quando não houver fundamento para alterá-las.

## 18. TRILHA D — EVIDÊNCIA INSUFICIENTE

Se não for possível recuperar informações historicamente úteis:

1. Demonstrar os recursos consultados.
2. Explicar os impedimentos.
3. Preservar as proxies existentes.
4. Produzir diagnóstico conclusivo das lacunas.
5. Preparar uma estratégia de obtenção de evidência oficial.

Não repetir consultas indefinidamente.

Não criar versões ou datas sintéticas.

---

# PARTE VII — REVISÃO DOS CONTRATOS

## 19. CONTRATOS FISCAIS

Reavaliar:

- F0 — Transferegov.
- F1 — Transferegov + CAPAG.
- F2 — Transferegov + SICONFI.
- F3 — Transferegov + CAPAG + SICONFI.

Distinguir três eixos de qualificação:

### A. Integridade

IDs, população, rótulos, datas e valores tecnicamente consistentes.

### B. Viabilidade estatística

Suporte das classes, períodos, municípios e variáveis para uma futura avaliação.

### C. Validade temporal

Disponibilidade dos indicadores e estabilidade das versões históricas.

Não liberar contratos automaticamente por melhora na cobertura.

Não exigir comprovação PIT absoluta para classificar uma matriz explicitamente retrospectiva como experimental, mas jamais apresentá-la como historicamente validada.

Preparar populações comuns para comparações futuras.

Não executar modelos.

---

# PARTE VIII — TESTES

## 20. VERIFICAÇÕES OBRIGATÓRIAS

Executar:

1. Integridade dos arquivos de origem.
2. Hashes.
3. Identificação de municípios.
4. Identificação de demonstrativos.
5. Exercícios e períodos.
6. Semântica das datas.
7. Separação entre primeira homologação e retificação.
8. Identificação de versões.
9. Comparação de valores entre versões.
10. Reconstrução dos atrasos 4K.
11. Aplicação de regras temporais.
12. Preservação de cenários originais.
13. Seleção as-of.
14. Exclusão de informação futura conforme o contrato.
15. Preservação de nulos.
16. Cobertura individual.
17. Cobertura conjunta.
18. Consistência `n_all <= n_any`.
19. Preservação dos 5.359 IDs.
20. Preservação das partições.
21. Preservação do alvo.
22. Preservação dos 242 censurados.
23. Integridade do E06.
24. Reprodutibilidade da nova auditoria.

Verificar disponibilidade de `pytest`.

Se indisponível, utilizar testes independentes disponíveis.

Não instalar dependências sem autorização.

Não declarar testes não executados como aprovados.

---

# PARTE IX — ENTREGÁVEIS

## 21. NOVO NAMESPACE

Criar:

`dados/analitico/auditoria_temporal_fiscal/versoes/<versao>/`

Entregáveis sugeridos:

### SICONFI

- `siconfi/dicionario_datas.csv`
- `siconfi/historico_homologacoes.csv`
- `siconfi/historico_retificacoes.csv`
- `siconfi/versoes_recuperadas.csv`
- `siconfi/comparacao_valores_versoes.csv`

### CAPAG

- `capag/linha_tempo_edicoes.csv`
- `capag/inventario_publicacoes.csv`
- `capag/revisoes_identificadas.csv`
- `capag/comparacao_edicoes.csv`

### Defasagens

- `defasagens/reproducao_4k.csv`
- `defasagens/distribuicoes_auditadas.csv`
- `defasagens/comparacao_proxies.csv`
- `defasagens/impacto_cobertura.csv`

### Contratos

- `contratos/classificacao_temporal.csv`
- `contratos/populacoes_comuns.csv`
- `contratos/qualificacao_f0_f3.json`

### Documentação

- `README.md`
- `METODOLOGIA_DISPONIBILIDADE_TEMPORAL.md`
- `LIMITACOES_EVIDENCIA_HISTORICA.md`
- `manifesto.json`
- `checksums.sha256`

Produzir somente artefatos sustentados por resultados reais.

Não criar arquivos vazios para simular recuperação de versões.

## 22. RELATÓRIOS

Gerar:

`RELATORIO_ETAPA4T_AUDITORIA_TEMPORAL_FISCAL.md`

`CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4T.md`

O relatório deve explicar os achados de forma quantitativa e permitir reproduzir as decisões.

---

# PARTE X — RESULTADO OBRIGATÓRIO

Encerrar com:

**CONTAGENS 4S.1 REPRODUZIDAS:** sim / não.

**SICONFI — PRIMEIRA HOMOLOGAÇÃO:** recuperada / parcial / indisponível.

**SICONFI — RETIFICAÇÕES IDENTIFICADAS:** quantidade.

**SICONFI — VERSÕES HISTÓRICAS DOS VALORES:** recuperadas / parciais / indisponíveis.

**SICONFI — VALORES MODIFICADOS POR RETIFICAÇÃO:** quantidade comprovada ou indeterminada.

**CAPAG — EDIÇÕES IDENTIFICADAS:** lista.

**CAPAG — DATAS DE PUBLICAÇÃO COMPROVADAS:** quantidade.

**CAPAG — REVISÕES IDENTIFICADAS:** quantidade.

**CAPAG — ALTERAÇÕES METODOLÓGICAS:** descrição.

**DEFA S AG ENS 4K:** reproduzidas / divergentes.

**DEFA S AG ENS RECALIBRADAS:** sim / não / parcialmente.

**FUNDAMENTO DA RECALIBRAÇÃO:** evidência utilizada.

**COBERTURA TREINO S1/S2/S3:** qualquer indicador, cinco indicadores e interseção CAPAG/SICONFI.

**MUDANÇAS DE ELEGIBILIDADE:** quantidade por cenário.

**MUDANÇAS DE VALOR:** quantidade por cenário.

**RISCO DE REVISÃO:** quantificado / parcial / indeterminado.

**CONTRATOS F0–F3:** situação individual.

**LIMITAÇÕES REMANESCENTES:** lista objetiva.

**EVIDÊNCIA TERRITORIAL ADICIONAL NECESSÁRIA:** sim / não; justificativa.

**TRILHA EXECUTADA:** A / B / C / D.

**TESTES:** aprovados, falhos e não executados.

**E06 PRESERVADO:** sim / não.

**PRONTO PARA HOMOLOGAÇÃO FISCAL FINAL:** sim / condicionado / não.

**PRÓXIMA AÇÃO RECOMENDADA:** decisão específica e fundamentada.

Não realizar treinamento.

Não modificar matrizes ou versões anteriores.

Não iniciar expansão territorial.

Não executar commit, push, merge, rebase, reset, clean ou fetch.

Concluir a investigação e executar a trilha correspondente com base nas evidências recuperadas.
