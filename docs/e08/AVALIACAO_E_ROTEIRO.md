# Parecer técnico e roteiro de implementação — 09/12/2026

## Decisão executiva

O Radar é útil como ferramenta de investigação municipal, mas a evidência atual não sustenta recomendar automaticamente captar ou recusar um projeto, prever um prazo individual confiável ou afirmar que melhorar a CAPAG encurta a espera. A prioridade profissional é alinhar a decisão comercial, comprovar os desfechos e preservar a informação disponível no momento da decisão. Acrescentar LightGBM é um experimento válido, não uma solução garantida.

Nesta revisão, as mudanças de interface ficaram exclusivamente em **Avaliação do modelo**. O Random Forest 5X e seus 1.542 resultados persistidos foram preservados. Foi acrescentado um experimento temporal independente, integração opcional de fotografias fiscais históricas, coleta verificável do Siconfi e um módulo exploratório de projeções/cenários orçamentários. **Não houve melhora demonstrada do MAE de 227,9 dias, substituição do modelo publicado ou implantação no Render.**

## 1. O que já existe e o que foi examinado

| Parte | Evidência examinada | Consequência |
|---|---|---|
| ETL na branch local `entrega_final` | Arquitetura Medallion, coletores, contratos temporais, documentação de variáveis, módulos E05/E06, testes e bases locais | Há infraestrutura de coleta e versionamento aproveitável; vários experimentos respondem a perguntas diferentes. |
| ETL `origin/feature/transferegov-historico-execucao` | Commit `a18f03ce6c631504ad759f141bf627e9232f7ed3`, scripts 5Q/5X, matriz 5P e parecer 5O | É a linhagem efetivamente usada pelo produto; foi lida via Git, sem trocar a branch de trabalho nem mesclar o histórico. |
| Radar local | Equivalente à `main` antes desta mudança; FastAPI/DuckDB, Next.js, adaptadores Siconfi/CAPAG, Parquets e manifestos | O produto lê predições persistidas, sem motor operacional de inferência de prazo. |
| Alvo financeiro E05/E06 | Documentação e implementações de primeiro desembolso, modelos binários e resultados E06 | Não pode ser comparado diretamente com o alvo administrativo 5X. |
| Entrega 8 | Todas as quatro páginas do PDF; rubrica também conferida visualmente | Rigor, reprodutibilidade e utilidade pesam mais que escolher um algoritmo sofisticado. |

A revisão cobriu a arquitetura, a linhagem dos dados/modelos e os caminhos envolvidos nas três dores; não é uma certificação individual de cada notebook ou de todos os módulos legados. O site público foi tentado, mas a ferramenta de consulta web não o abriu. A implementação foi conferida na aplicação local, com o cenário de João Pessoa e navegação entre as abas.

## 2. Diagnóstico do modelo atual

- O vencedor publicado é `S4_RandomForest_log1p`. O alvo é assinatura → primeira **observação** de `EM_EXECUCAO`; não é dinheiro recebido, execução física ou êxito da captação.
- A população 5P tem 4.242 instrumentos elegíveis com o evento observado; treino 2.700, validação 947 e teste 595. Instrumentos sem evento não representam negativos comprovados.
- O manifesto 5X registra teste 2022–2023 reutilizado, seleção retrospectiva e ausência de inferência operacional. O Radar reproduz esses resultados, não treina ao abrir a página.
- O parecer 5O já registra **NO-GO** para classificação/sobrevivência de `EM_EXECUCAO`: entre 895 casos sem evento, não foi comprovado acompanhamento completo; O1=0. Usar a última situação registrada como prova de acompanhamento criaria censura artificial.
- Separar por ano de assinatura não basta: uma assinatura de 2018 com evento observado em 2022 não poderia fornecer seu rótulo a um modelo treinado em janeiro de 2020. O novo experimento aplica esse corte também aos rótulos.
- O MAE precisa ser lido contra a mediana por modalidade e por ano, com distribuição dos erros. As caudas não devem ser removidas apenas para produzir um número menor. Minimizar erro quadrático em `log1p(y)` tampouco equivale a minimizar MAE em dias.
- O relatório E06 existente mostra ganho essencialmente explicado por modalidade e fraca ordenação dentro de cada modalidade. A documentação do primeiro desembolso relata desempenho próximo à média simples e mudança de regime. Isso reforça a necessidade de novos atributos e desfechos melhores, sem prometer que árvores resolverão o problema.

## 3. Avaliação do plano proposto e da literatura

**Mais dados: sim, com disponibilidade temporal comprovada.** CAPAG/Siconfi/IBGE atuais podem enriquecer o diagnóstico atual. Não podem ser anexados retrospectivamente a todas as assinaturas. Precisam de município, ano-base, data efetiva de publicação, revisão/vintage, fonte e hash. Ano-base não é data de disponibilidade. Para IBGE, preferir séries oficiais/API/SIDRA e suas publicações, não raspagem do portal de cidades.

**LightGBM/Random Forest: candidatos adequados para tabelas, sem garantia de ganho.** O benchmark de Grinsztajn, Oyallon e Varoquaux (NeurIPS 2022) fundamenta testar árvores em dados tabulares. Não estabelece que um estimador vencerá nesta população, nem resolve alvo incompleto ou vazamento: [artigo](https://proceedings.nips.cc/paper_files/paper/2022/hash/0378c7692da36807bdec87ab043cdadc-Abstract-Datasets_and_Benchmarks.html).

**Regressão logística: apropriada para probabilidades, não diretamente para dias.** Pode estimar receber em 12/24 meses quando há acompanhamento suficiente, ou o risco de evento por intervalo em sobrevivência discreta. Exige lidar corretamente com censura e eventos concorrentes, como cancelamento. A literatura de sobrevivência distingue explicitamente esses problemas da regressão comum: [Bender et al., A General Machine Learning Framework for Survival Analysis](https://arxiv.org/abs/2006.15442). Hoje o histórico administrativo não atende ao contrato de censura necessário.

**What if: sensibilidade preditiva não identifica efeito causal.** Trocar a entrada CAPAG de B+ para A+ mantém fixos fatores que provavelmente também mudariam na realidade. Coston, Kennedy e Chouldechova (NeurIPS 2020) mostram a importância dos fatores que confundem a decisão e o desfecho: [artigo](https://proceedings.neurips.cc/paper/2020/file/2b64c2f19d868305aa8bbc2d72902cc5-Paper.pdf). Cenários plausíveis devem variar premissas controláveis e registrar restrições; a interpretação causal requer outro desenho e hipóteses verificáveis.

**CAPAG não é sinônimo de oportunidade de projeto.** O Tesouro a apresenta no contexto de risco para novas operações de crédito com garantia da União. Não deve ser convertida pelo aplicativo em regra universal de elegibilidade de qualquer transferência: [descrição oficial](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag). A prévia também não é uma decisão definitiva para uma operação específica.

**Projeção futura deve declarar o indicador e o horizonte.** Persistência e tendência são referências importantes, comparadas em origens temporais equivalentes, conforme Hyndman e Athanasopoulos: [Forecasting: Principles and Practice](https://otexts.com/fpp3/toolbox.html). Faixas conformais não autorizam prometer cobertura sob qualquer mudança de regime; avaliar dependência e drift é necessário: [Gibbs e Candès, 2024](https://www.jmlr.org/beta/papers/v25/22-1218.html).

## 4. Experimento executado nesta revisão

Matriz congelada 5P, SHA-256 `e1fc3b6a09a95250886017dacd8427323c5f452e5cce0c62ff40e6dcd4430413`. Entradas básicas: município, modalidade, ano e mês de assinatura. Sem valor atual, CAPAG atual, status posterior, duração ou desembolsos nas entradas. Modelos fixados antes da abertura do novo resultado: mediana por modalidade, RF com alvo logarítmico, HistGradientBoosting com perda absoluta e LightGBM com perda absoluta. Semente 42.

No ajuste para validação, somente eventos conhecidos antes de 01/01/2020: 2.161 linhas; 539 rótulos futuros excluídos. A seleção usa média dos MAEs anuais de 2020 e 2021, dando o mesmo peso às duas safras. No diagnóstico do teste, reajuste com 2.646 eventos conhecidos antes de 01/01/2022. O conjunto de teste é o mesmo previamente aberto no projeto, explicitamente reutilizado.

| Modelo | MAE 2020 | MAE 2021 | Média anual |
|---|---:|---:|---:|
| Mediana por modalidade | 188,4 | 196,9 | 192,6 |
| Random Forest log | 409,7 | 277,1 | 343,4 |
| HistGradientBoosting MAE | 312,7 | 214,8 | 263,8 |
| LightGBM MAE | 301,5 | 205,4 | 253,5 |

Venceu a referência simples. MAE diagnóstico 2022–2023: **274,8 dias**, n=595. Por modalidade: contrato de repasse 231,2 (n=455), convênio 416,4 (n=140). Por ano: 2022 375,1 (n=231), 2023 211,2 (n=364). Não há resultado de termos de compromisso. O bootstrap municipal pareado tem ganho zero contra o baseline, pois ele próprio foi selecionado. Não é evidência independente de generalização.

Esse protocolo altera o treino, preservando as linhas avaliadas; os 274,8 e 227,9 dias não formam uma comparação controlada de algoritmos. Não houve substituição do modelo 5X. A ausência de ganho foi registrada em vez de procurar uma configuração vencedora no teste. O experimento ainda sofre seleção retrospectiva de quem teve evento; a purga temporal não elimina esse viés.

## 5. O que a aplicação passa a oferecer

Na aba **Avaliação do modelo**:

1. Projeção explícita de receitas realizadas e despesas pagas, de um a três anos após o último exercício disponível. Com a série atual, 2026–2028; 2026 já está em andamento, portanto não são três anos necessariamente posteriores à data de consulta.
2. Comparação entre referência e cenário, com variações anuais adicionais entre −30% e +30%. Esses limites são domínio de entrada do simulador, não limiares de decisão ou limites fiscais.
3. Quatro anos consecutivos válidos são o mínimo de funcionamento. Com 2022–2025, o retrospecto tem apenas duas origens, 2024 e 2025. Escolhe-se persistência ou tendência pelo MAE dessas duas origens; isso não é validação independente. Os dados históricos consultados hoje também podem ter sido revisados.
4. Faixa de estresse = referência ± maior erro anual observado × horizonte, com piso zero. Não é intervalo calibrado. O cenário é referência × `(1 + variação/100)^h`, sem atribuição causal.
5. Seleção de hipótese CAPAG acompanhada de aviso de efeito quantitativo **não estimável**. A nota sozinha não modifica os prazos ou os fluxos projetados. O cenário quantitativo CAPAG → indicadores continua não resolvido pelos dados atuais.
6. Relatório da auditoria temporal, separado dos números 5X existentes.

João Pessoa possui fotografia Siconfi de 09/12/2026, quatro anos completos, hashes dos registros e do adaptador. Demais municípios usam a API ao consultar a nova rota; quando ela falha ou há lacunas, não se inventam valores. O coletor permite congelar qualquer código válido da PB. A base CAPAG/IBGE existente foi preservada; não se alegou treinar com histórico novo dessas fontes.

Como exemplo exploratório, a referência de receita 2027 de João Pessoa é R$ 6,343 bilhões; com +5% adicionais acumulados por dois anos, R$ 6,993 bilhões. Isso é aritmética de cenário sobre uma tendência curta, não evidência de que a cidade obterá essa receita ou poderá empregá-la em um projeto. Receita menos despesa paga não mede caixa livre, dinheiro ocioso nem autorização orçamentária.

## 6. Roteiro exato para um produto profissional

| Ordem | Trabalho | Evidência de conclusão |
|---|---|---|
| 1 | Validar com a Inovvatis qual oportunidade é decidida, por quem e semanalmente/mensalmente; distinguir projeto federal, orçamento próprio e operação de crédito | Registro datado; lista de decisões reais; custos de investigar uma oportunidade e perder uma oportunidade; capacidade de análise por ciclo |
| 2 | Definir unidade **município × oportunidade/proposta × data de decisão**, incluindo casos não contratados; escolher alvo financeiro/administrativo compatível | Contrato de alvo, horizonte e população; eventos concorrentes; exclusões e acompanhamento individual auditáveis |
| 3 | Para prazo de recurso, testar primeiro desembolso positivo em 12/24 meses e sobrevivência, somente após comprovar cobertura e datas; manter cancelamentos como concorrência | Conciliação com ordens/desembolsos e amostra manual; nenhum ausente convertido automaticamente em negativo |
| 4 | Versionar CAPAG, RREO/DCA/RGF e população histórica com data de publicação e revisão. Reutilizar adaptadores oficiais existentes; guardar respostas e hashes | Painel por município/publicação; chaves únicas; missing e cobertura por safra; `join_context` nunca traz publicação futura ou com mais de 730 dias |
| 5 | Adicionar órgão/programa/objeto e valores originais comprovados, capacidade institucional e histórico estritamente anterior. Fazer ablação com/sem contexto fiscal | Contrato de disponibilidade por coluna; ganho incremental medido com a mesma população; transformações dentro do treino |
| 6 | Fixar protocolo antes do teste: origens móveis, purga dos rótulos, hiperparâmetros internos, controle de dependência municipal e comparação com referências simples | Previsões fora da amostra por safra; bootstrap por município; nenhum ajuste escolhido pelo teste; coorte prospectiva congelada para confirmação |
| 7 | Comparar logística/sobrevivência discreta, LightGBM adequado ao alvo e alternativa florestal. Usar MAE em dias para prazo observado; Brier/calibração/PR-AUC para probabilidade; IPCW quando aplicável | Melhora consistente e relevante para a decisão, IC do ganho, análise por modalidade/porte/região e faixas de erro; critérios de censura satisfeitos |
| 8 | Definir priorização por capacidade e utilidade B/C com o demandante; evitar limiar arbitrário de 0,5 | Quantas oportunidades adicionais são identificadas por ciclo e custo por investigação; validação humana dos casos selecionados |
| 9 | Para CAPAG, definir cenários de componentes fiscais plausíveis, com restrições conjuntas e método oficial vigente. Separar simulação contábil, sensibilidade preditiva e inferência causal | Indicadores realmente disponíveis; cenários dentro do suporte; explicação por caso; nenhum “efeito causal” sem identificação e validação próprias |
| 10 | Para orçamento, ampliar série e vintages, avaliar sazonalidade/inflação e backtests de cada horizonte; comparar com persistência e crescimento simples | Erros fora da amostra por horizonte e município; limites e deriva; suspensão de previsão quando os dados não suportam o horizonte |
| 11 | Publicar em homologação com contrato API versionado, snapshots, monitoramento e rollback; só então substituir o modelo em produção | Testes das abas antigas, revisão da model card, registro de aprovação operacional pela equipe e rastreabilidade da versão de dados/modelo |

O orçamento e as oportunidades podem mudar sem mudança de CAPAG. O produto deve apoiar a investigação de um projeto específico, não classificar municípios como bons/ruins ou confundir uma nota fiscal com necessidade social. Até cumprir os gates, manter o produto como apoio exploratório, com decisão humana.

## 7. Entrega 8: atendimento e lacunas reais

O PDF exige entrega única `E08_equipeXX_final.zip`, com README de uma página, relatório de até 12 páginas mais apêndices, model card, mesmos slides de 09/12, matriz de feedback, devolutiva e evidências datadas, contribuições individuais e código na tag `v1.0-final`. Não foram fabricados slides, participantes, assinaturas, retornos da organização, autoria individual ou commits de estudantes.

| Critério | Tratamento nesta revisão | O que a equipe ainda precisa concluir |
|---|---|---|
| Utilidade 20% | Cenários quantitativos de planejamento e limites exibidos | Validar decisões, custos e capacidade com a organização |
| Rigor 25% | Baseline, perda MAE, purga de rótulos, teste reutilizado declarado; resultado negativo preservado | Validar desfechos e contexto histórico; obter avaliação prospectiva |
| Reprodutibilidade 20% | Dependências E08 fixadas, seeds, commit/hash de entrada, coleta com hashes e replay, comandos e testes | Validar ambiente limpo de todo o legado e consolidar dependências do pacote final |
| Produto 20% | Alterações confinadas à aba solicitada; documentação de uso e model card complementar | Revisar com a organização; homologar antes de publicar |
| Comunicação 15% | Parecer, roteiro, registro de feedback técnico e declaração de IA | Slides, defesa, relatório final e devolutiva oficiais da equipe |

O cronograma do documento prevê demonstração/defesa em 10/12 e entrega em 13/12/2026 às 23h59. Entre 10 e 13/12, orienta incorporar feedback, não iniciar novas análises. Esta avaliação está datada de 09/12. O novo benchmark não deve ser apresentado como resultado já aprovado pelo professor ou pelo demandante.

Para o pacote final, conferir todas as 12 seções do relatório indicadas no PDF, inclusive erros/equidade, limiar/operação, abordagens descartadas, quadro de mudanças desde 03/12 e uso de IA. O guia operacional e a model card complementar desta pasta subsidiam esses artefatos; não substituem a entrega completa.

## 8. Declaração de uso de IA desta revisão

Ferramenta: Codex/OpenAI. Finalidade: revisão de repositórios e literatura, desenho e implementação dos módulos `e08_temporal`, `planning.py`, `model-planning.tsx`, suas integrações, testes e documentação E08. Esses blocos foram influenciados/gerados com IA e verificados por execução dos testes e build. A equipe deve revisar, assumir a responsabilidade e estar apta a explicar cada trecho. Não atribuir esta contribuição automaticamente a um integrante nem apresentar evidência de extensão que não ocorreu.
