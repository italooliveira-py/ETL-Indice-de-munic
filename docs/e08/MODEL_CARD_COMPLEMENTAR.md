# Model card complementar — 09/12/2026

Status: **pesquisa retrospectiva e projeção exploratória**. Documenta os acréscimos E08; não substitui o Random Forest 5X publicado. Não há tag `v1.0-final` criada nesta revisão. Registrar tag e responsáveis após a revisão final da equipe.

| Campo | Auditoria do prazo administrativo | Projeção e cenários orçamentários |
|---|---|---|
| Finalidade | Verificar ganho sobre referência simples sob corte temporal dos rótulos | Apoiar investigação de receita/despesa com premissas explícitas |
| Usuário | Equipe técnica e avaliadores | Analista da Inovvatis, com revisão humana |
| Fora de escopo | Autorizar projetos; prever fracasso, desembolso ou prazo para novo instrumento | Afirmar caixa livre, elegibilidade, CAPAG futura ou efeito causal |
| Dados | Matriz 5P, 4.242 casos com evento; commit/hash no relatório | RREO Anexo 01, 6º bimestre, 2022–2025. João Pessoa congelada em 09/12/2026; demais municípios por API/fotografia publicada |
| Unidade/alvo | Instrumento; dias assinatura → primeira observação de EM_EXECUCAO, condicionado à observação | Município/ano; receitas realizadas e despesas pagas nominais; até três anos após o último exercício |
| Modelo | Mediana por modalidade, RF log, HistGradientBoosting L1 e LightGBM L1 | Persistência ou tendência do primeiro ao último ponto |
| Estimação | Pré-processamento no treino; corte de assinatura e observabilidade dos rótulos | Último valor ou último valor + inclinação × horizonte; piso zero |
| Hiperparâmetros | Seed 42; RF 200 árvores, profundidade 10, folha mínima 5; HGB 150 iterações, 7 folhas, mínimo 30, L2=5; LGBM 150 árvores, taxa .03, 7 folhas, mínimo 30, L2=5 | Sem busca; empate favorece persistência; mínimo quatro anos consecutivos; máximo três anos projetados |
| Avaliação | Média dos MAEs de validação 2020/2021; teste 2022/2023 reutilizado | Duas previsões anuais de origem móvel; mesmo retrospecto escolhe método e mede erro; sem avaliação independente |
| Resultado | Mediana selecionada; MAE teste 274,8 dias, igual ao baseline. Não demonstrou melhora sobre 5X | João Pessoa: tendência em ambas as séries; MAE receita R$136,3 mi, despesa R$323,7 mi. Persistência: R$551,8 mi e R$528,0 mi. Dois erros por indicador não sustentam precisão geral |
| Grupos | MAE contrato de repasse 231,2 (455); convênio 416,4 (140). 2022 375,1; 2023 211,2. Sem termos de compromisso | Sem validação estadual por porte/região; não generalizar João Pessoa |
| Limiar | Nenhum limiar operacional; promoção bloqueada | Sem limiar de aprovação; ±30% é domínio do cenário, não limite fiscal |
| Explicação | Entradas conhecidas na assinatura e baseline; nenhuma interpretação causal | Fórmula/histórico exibidos; percentuais são premissas; CAPAG isolada não altera resultados |
| Incerteza | Bootstrap pareado municipal; ganho zero pois baseline selecionado. Seleção condicionada ao evento permanece | Faixa de estresse heurística, sem cobertura garantida; série curta e revisões fiscais |
| Riscos | Seleção retrospectiva, mudança de regime, município como proxy, erros desiguais | Confundir fluxo com caixa livre, causalidade indevida, extrapolação linear, fonte indisponível/desatualizada |
| Manutenção | Rever após validar desfecho/censura e obter avaliação adequada | Atualizar após fechamento/revisão; ampliar vintages/backtests; suspender em lacunas |
| Responsabilidade | Equipe técnica; responsável nominal ainda não informado | Equipe técnica e organização; nomes ainda não informados |

Os limites devem permanecer na interface. Não usar amostras pequenas para ranquear qualidade de municípios ou excluir comunidades. O produto permanece apoio exploratório à investigação.
