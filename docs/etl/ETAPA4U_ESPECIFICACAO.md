# CODEX — ETAPA 4U: RECUPERAÇÃO DIRIGIDA DE EVIDÊNCIAS HISTÓRICAS E DECISÃO DE FECHAMENTO FISCAL

## 1. MISSÃO

Atue como engenheiro de dados sênior e auditor de dados públicos temporais.

A Etapa 4T confirmou a integridade dos contratos fiscais, mas não recuperou as datas de primeira homologação nem as versões originais dos valores SICONFI.

A presente etapa deve investigar essa lacuna de maneira direcionada, sem repetir grandes coletas e sem modificar as matrizes existentes.

Objetivos:

1. Determinar se o histórico oficial permite recuperar datas de primeira homologação.
2. Determinar se versões anteriores de declarações e valores são acessíveis.
3. Confirmar a semântica do status `RE`.
4. Auditar a representatividade dos 155 registros utilizados na 4T frente aos 5.196 registros históricos da etapa anterior.
5. Identificar publicações e revisões CAPAG efetivamente datáveis.
6. Estabelecer critérios objetivos para continuar ou encerrar a investigação temporal.

Não treinar modelos, ampliar estados ou alterar o E06.

Não executar operações Git.

## 2. REFERÊNCIAS

Worktree:

`<repo-root>`

Etapa 4T:

`dados/analitico/auditoria_temporal_fiscal/versoes/4t1a7c9e3b5d0f2e6a8c/`

Etapa 4S.1:

`dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c/`

Consultar manifestos, códigos e relatórios das etapas anteriores antes de executar.

Preservar:

- 5.359 instrumentos maduros.
- 3.711 no treino.
- 1.023 na validação.
- 625 no teste.
- 242 censurados em separado.
- 223 municípios.
- Alvo `y_1_sem_desembolso_365`.
- Proxies S1/S2/S3 originais.

Contagens corrigidas do treino:

S1: algum SICONFI 1.574; cinco indicadores 273; CAPAG + SICONFI 718.

S2: algum SICONFI 1.574; cinco indicadores 273; CAPAG + SICONFI 718.

S3: algum SICONFI 1.554; cinco indicadores 273; CAPAG + SICONFI 718.

## 3. AUDITORIA DOS EXTRATOS

Localizar a origem dos 155 registros examinados na 4T.

Comparar com o universo de 5.196 registros anteriormente extraídos.

Apurar:

- Arquivos de origem.
- Municípios.
- Exercícios.
- Demonstrativos.
- Intervalo temporal.
- Filtros de seleção.
- Registros coincidentes.
- Registros não utilizados.
- Disponibilidade dos campos de data.
- Distribuição dos códigos de status.

Determinar se a amostra da 4T é adequada à investigação ou se os registros históricos locais oferecem informações adicionais.

Não supor que as duas bases representam o mesmo universo.

Não executar nova coleta dos registros já disponíveis e íntegros.

## 4. INVESTIGAR O STATUS RE

Consultar documentação oficial do SICONFI para identificar a semântica do valor `RE` no campo `status_relatorio`.

Confrontar a documentação com registros concretos.

Não presumir que `RE` significa retificação.

Se estiver relacionado a retificação:

- Identificar a declaração.
- Identificar exercício e município.
- Verificar data.
- Identificar eventuais homologações anteriores.
- Investigar se há versões acessíveis.
- Verificar se existem valores anteriores e posteriores comparáveis.

Registrar separadamente:

- Status identificado documentalmente.
- Retificação efetivamente demonstrada.
- Data de retificação.
- Alteração de valores demonstrada.
- Informações indisponíveis.

## 5. PROVA DE CONCEITO DO HISTÓRICO OFICIAL SICONFI

Referências oficiais:

https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf

https://apidatalake.tesouro.gov.br/docs/siconfi/

Selecionar uma amostra pequena e justificável de declarações, contemplando:

- Exercícios 2015–2018.
- Registros com status RE.
- Registros sem indicação de retificação.
- Municípios com indicadores fiscais completos.
- Municípios com indicadores parcialmente ausentes.

Para cada declaração, tentar identificar:

1. Primeira homologação.
2. Data da última homologação.
3. Eventos de retificação.
4. Identificadores das versões.
5. Existência de arquivos históricos.
6. Valores de cada versão.

Utilizar exclusivamente meios públicos e acessos autorizados.

Não contornar controles de sessão, autenticação ou limites de acesso.

Se a interface não puder ser utilizada automaticamente, documentar o procedimento manual reproduzível com os parâmetros e identificadores necessários.

Não substituir a ausência de acesso por datas inferidas.

## 6. INVESTIGAÇÃO CAPAG

Utilizar os 16 recursos identificados na 4T.

Priorizar os dois recursos catalogados como revisão e os arquivos estruturados de 2021, nos quais foram identificadas 35 células divergentes.

Verificar:

- Se as versões representam a mesma edição.
- Se possuem datas de publicação verificáveis.
- Se houve mudança de metodologia.
- Se os 35 valores diferentes representam revisões efetivas, mudanças de período ou diferenças estruturais.
- Quais campos mudaram.
- Quais municípios foram afetados.
- Se versões antigas permanecem acessíveis.

Para layouts multilinha, investigar uma amostra controlada e documentar a necessidade de parser específico.

Não forçar comparações de estruturas incompatíveis.

## 7. CLASSIFICAÇÃO DA EVIDÊNCIA

Para cada indicador fiscal, separar:

**A — PIT demonstrado:** data e conteúdo da versão historicamente disponível comprovados.

**B — Evidência parcial:** data de evento ou disponibilização demonstrada, conteúdo histórico não integralmente recuperado.

**C — Disponibilidade presumida:** proxy baseada em regra explícita.

**D — Inadequado:** informação posterior ou incompatível com a previsão.

Não promover B ou C para A sem recuperar evidências correspondentes.

Não considerar primeira homologação equivalente à primeira publicação pública sem comprovação.

## 8. DECISÃO SOBRE DEFASAGENS

Preservar os cenários S1/S2/S3.

Recalibrar somente se houver evidência adicional suficiente.

Caso sejam recuperadas datas históricas:

- Comparar com as distribuições da Etapa 4K.
- Calcular atrasos por demonstrativo e exercício.
- Distinguir primeira homologação de retificação.
- Investigar representatividade da amostra.
- Medir o efeito de novas regras sobre a cobertura, sem utilizar Y para escolhê-las.

Não reduzir atrasos para aumentar o número de instrumentos cobertos.

Se as evidências permanecerem insuficientes, manter as proxies originais.

## 9. CRITÉRIOS DE CONTINUIDADE

### Trilha A — Evidência histórica recuperável

Se a POC demonstrar acesso reproduzível a datas e versões:

- Preservar evidências.
- Implementar extrator controlado.
- Ampliar apenas aos registros necessários para a população atual.
- Avaliar valores alterados.
- Preparar novos cenários em namespace isolado.

### Trilha B — Datas recuperáveis, valores não

- Documentar datas.
- Distinguir evento e conteúdo.
- Preparar comparação com proxies atuais.
- Manter valores atuais classificados como condicionados.
- Não declarar PIT comprovado.

### Trilha C — Evidência insuficiente

Se não houver acesso reproduzível ao conteúdo histórico:

- Encerrar a tentativa automatizada desta frente.
- Preservar diagnóstico e procedimentos manuais.
- Manter S1/S2/S3.
- Recomendar homologação do pacote como experimental retrospectivo condicionado, caso a integridade estrutural e contábil esteja preservada.
- Não solicitar novas etapas indefinidas sem uma fonte adicional concreta.

A impossibilidade de comprovação PIT não deve ser disfarçada, mas também não deve provocar tentativas repetitivas sem nova hipótese técnica.

## 10. TESTES

Verificar:

- Integridade dos arquivos.
- Identificadores das declarações.
- Semântica dos status.
- Datas.
- Diferenciação entre homologação e retificação.
- Conteúdo das versões.
- Comparações CAPAG.
- Contagens 4S.1.
- Preservação das proxies.
- Cardinalidade, IDs e partições.
- Integridade E06.
- Hashes e reprodutibilidade.

Usar testes existentes.

Não instalar dependências sem autorização.

Não declarar testes não executados como aprovados.

## 11. ENTREGÁVEIS

Criar:

`dados/analitico/evidencias_historicas_fiscais/versoes/<versao>/`

Produzir:

- Inventário de evidências SICONFI.
- Reconciliação 155 versus 5.196.
- Análise do status RE.
- Prova de conceito de histórico.
- Evidências de versões, quando recuperadas.
- Linha do tempo de revisões CAPAG.
- Comparação documentada das edições.
- Matriz de classificação A/B/C/D.
- Diagnóstico de recalibração.
- Recomendação de continuidade ou fechamento.
- Manifesto e hashes.

Gerar:

`RELATORIO_ETAPA4U_EVIDENCIAS_HISTORICAS_FISCAIS.md`

`CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4U.md`

## 12. RESULTADO FINAL OBRIGATÓRIO

Encerrar com:

**EXTRATOS 155/5.196:** relação identificada e representatividade.

**STATUS RE:** significado confirmado / inconclusivo.

**PRIMEIRA HOMOLOGAÇÃO:** recuperada / parcial / indisponível.

**RETIFICAÇÕES CONFIRMADAS:** quantidade.

**VERSÕES ORIGINAIS RECUPERADAS:** quantidade.

**ALTERAÇÕES DE VALORES COMPROVADAS:** quantidade.

**CAPAG — REVISÕES QUALIFICADAS:** quantidade e detalhes.

**CAPAG — DATAS DE PUBLICAÇÃO COMPROVADAS:** quantidade.

**PROXIES S1/S2/S3:** preservadas / recalibradas com justificativa.

**COBERTURA DO TREINAMENTO:** contagens por cenário, coerentes com 4S.1.

**CLASSIFICAÇÃO TEMPORAL:** A/B/C/D.

**CONTRATOS F0–F3:** situação de cada contrato.

**E06 PRESERVADO:** sim / não.

**TESTES:** aprovados, falhos e não executados.

**TRILHA EXECUTADA:** A / B / C.

**PRONTO PARA FECHAMENTO FISCAL:** sim / condicionado / não.

**PRÓXIMA AÇÃO:** decisão concreta, sem recomendar auditorias genéricas repetitivas.

Não treinar modelos.

Não alterar matrizes anteriores.

Não ampliar para outros estados.

Não executar operações Git.
