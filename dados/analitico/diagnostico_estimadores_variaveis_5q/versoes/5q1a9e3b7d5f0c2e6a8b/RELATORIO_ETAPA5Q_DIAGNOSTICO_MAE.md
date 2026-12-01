# RELATÓRIO ETAPA 5Q — DIAGNÓSTICO DO MAE

## Base e distribuição

**BASE 5P REPRODUZIDA:** sim.

**POPULAÇÃO PRINCIPAL:** 4242; **TREINO/VALIDAÇÃO/TESTE:** 2700/947/595.

**MAE ORIGINAL VALIDAÇÃO:** 195,605; **MAE ORIGINAL TESTE:** 269,690.

**P50/P90/P95/P99:** 528.0/1021.0/1242.0/1777.6 dias. Assimetria=1.663; acima de 365 dias=0.678; acima de 730=0.256; acima de 1.095=0.064.

O alvo apresenta cauda longa quando a média excede a mediana e a assimetria permanece positiva; os extremos foram preservados. Q-A/Q-B/Q-C/Q-D nos 50 maiores erros por partição: {'Q-A': 39, 'Q-B': 0, 'Q-C': 0, 'Q-D': 61}.

## Preditores e cenários

**PREDITORES PIT-A ADICIONAIS:** mês e trimestre de assinatura.

**PREDITORES PIT-B:** valor global originalmente pactuado; órgão concedente e vigência inicial não têm cobertura principal comprovada.

**PREDITORES REJEITADOS:** duração, data de entrada, estados posteriores, desembolsos, CAPAG/SICONFI/TSE/PNCP não comprovados, e qualquer variável derivada do alvo.

**MELHOR MODELO H0-A:** S4_RandomForest_log1p; MAE validação=171.303; MAE teste selecionado=227.914.

**MELHOR CENÁRIO EXPLORATÓRIO PIT-B:** S3_ExtraTrees; MAE validação=183.605. Esse ganho, se existente, não é válido como melhoria PIT nem como recomendação operacional.

**GANHO DE ALGORITMO:** compararacao_algoritmos.csv; a comparação isola S1 mantendo H0-A.

**GANHO DE NOVAS VARIÁVEIS:** compararacao_variaveis.csv; S2 adiciona somente mês/trimestre PIT-A.

**EFEITO DA TRANSFORMAÇÃO LOG:** compararacao_transformacoes.csv; previsões foram revertidas para dias.

**EFEITO DA ESTIMAÇÃO ROBUSTA:** S5/HUBER está nas métricas, sem truncar extremos.

## Hipóteses

- **H1:** não sustentada; RF permanece entre os melhores — efeito de algoritmo avaliado sem alterar H0-A.
- **H2:** não sustentada — novas variáveis PIT-A foram limitadas a calendário da assinatura.
- **H3:** sustentada — distribuição e cauda quantificadas, sem remoção de extremos.
- **H4:** inconclusiva — heterogeneidade descrita por modalidade e ano.
- **H5:** não sustentada — inconsistências não foram corrigidas silenciosamente.
- **H6:** sustentada — qualquer resultado continua condicionado a transições documentadas e teste reutilizado.

**APLICABILIDADE OPERACIONAL:** não demonstrada.

**JUSTIFICATIVA:** S0–S5 foram comparados com a mesma população; seleção ocorreu na validação. O teste foi reutilizado uma única vez para S0 e a configuração escolhida. S3 PIT-B é exploratório e não sustenta uso prospectivo.

**DEPENDÊNCIAS INSTALADAS:** nenhuma. **OPERAÇÕES GIT:** nenhuma. **PACOTES ANTERIORES:** preservados.


## Campos obrigatórios de encerramento

**MEDAE ORIGINAL BASELINE VALIDAÇÃO/TESTE:** 143.500/251.500.

**CASOS EXTREMOS CONSISTENTES:** 39 nos 100 casos selecionados; **CASOS COM INCONSISTÊNCIA COMPROVADA:** 0.

**MELHOR MODELO PIT-A AMPLIADO:** S2_RandomForest; MAE validação=181.502; teste não executado para S2, pois o teste reutilizado foi reservado à configuração selecionada pela validação.

**GANHO DE ALGORITMO:** melhor S1=ExtraTrees com MAE=182.921; comparação contra S0 em `comparacao_algoritmos.csv`.

**GANHO DE NOVAS VARIÁVEIS:** S2 RandomForest delta MAE=-3.711 dias contra S0.

**EFEITO DA TRANSFORMAÇÃO LOG:** S4 RandomForest delta MAE=-13.911 dias contra S0.

**EFEITO DA ESTIMAÇÃO ROBUSTA:** Huber S5 MAE=241.398; sem ganho contra S0.

**MAE POR MODALIDADE:** CONTRATO DE REPASSE: 200.6 (n=1149); CONVENIO: 247.5 (n=393).

**MAE POR PERÍODO:** 2020: 212.9 (n=259); 2021: 174.8 (n=688); 2022: 365.6 (n=231); 2023: 186.4 (n=364).

## Classificação final das hipóteses

**H1:** parcialmente sustentada — ExtraTrees foi o melhor algoritmo S1 na validação (MAE=182.921, contra RF=185.214), mas a diferença não recebeu teste independente novo.

**H2:** parcialmente sustentada — a adição de mês/trimestre em S2 reduziu o MAE em 3.711 dias na validação, sem comprovar suficiência de atributos administrativos ausentes.

**H3:** sustentada quanto à presença de cauda longa — assimetria=1.663; isso explica heterogeneidade do erro, mas não estabelece causalidade.

**H4:** sustentada descritivamente — há heterogeneidade por modalidade e período; os grupos permanecem observacionais e não autorizam extrapolação causal.

**H5:** não sustentada nos casos extremos auditados — Q-C=0; ausência de inconsistência comprovada não prova ausência de erro documental na base inteira.

**H6:** sustentada — o alvo depende de transição `EM_EXECUCAO` observada; não há validação populacional operacional.
