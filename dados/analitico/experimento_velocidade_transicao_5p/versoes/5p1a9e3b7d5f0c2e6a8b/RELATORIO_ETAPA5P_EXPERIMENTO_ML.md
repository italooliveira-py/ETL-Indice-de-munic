# RELATÓRIO ETAPA 5P — EXPERIMENTO DE VELOCIDADE DE TRANSIÇÃO

## Resumo obrigatório

**POPULAÇÃO ORIGINAL:** 5601.

**INSTRUMENTOS COM EVENTO OBSERVADO:** 4473.

**INSTRUMENTOS ELEGÍVEIS AO NOVO ALVO:** 4473 candidatos; 4242 na modelagem principal e 231 na coorte 2024 separada.

**EXCLUÍDOS:** 895 sem evento; 218 anteriores à assinatura; 15 simultâneos fora do principal; 231 da coorte 2024 separados.

**DURAÇÕES VÁLIDAS:** 4473 candidatos, todas positivas.

**CLASSE 1 — ATÉ 365 DIAS:** 1445 no conjunto candidato; 1365 na modelagem principal.

**CLASSE 0 — APÓS 365 DIAS:** 3028 no conjunto candidato; 2877 na modelagem principal.

**TREINO:** 2700; **VALIDAÇÃO:** 947; **TESTE:** 595 reutilizado; **COORTE 2024:** 231 separada.

**PREDITORES H0-A:** modalidade, código IBGE e ano de assinatura. Tipo de instrumento foi tratado como alias de modalidade e não duplicado.

**PREDITORES EXCLUÍDOS POR PIT:** órgão concedente, valor original pactuado, vigência inicial, CAPAG, SICONFI, TSE, PNCP e variáveis derivadas do evento.

**AUDITORIA DE MATURIDADE:** PASS para avaliação retrospectiva condicionada; não é simulação PIT operacional. O teste 2022-2023 foi reutilizado de experimentos anteriores; não é confirmação independente inédita.

**GATE P1:** PASS. **GATE P2:** PASS. **GATE P3:** PASS.

**TREINAMENTO DE REGRESSÃO:** executado. **TREINAMENTO DE CLASSIFICAÇÃO:** executado. **GATE P4:** PASS. **GATE P5:** PASS.

## Comparação quantitativa

As tabelas completas estão em `metricas_regressao.csv`, `comparacao_baselines_regressao.csv`, `metricas_classificacao.csv` e `comparacao_baselines_classificacao.csv`. Todas as métricas de validação e teste usam os mesmos IDs por modelo e partição; nenhum ajuste foi feito no teste.

**MAE DOS BASELINES E MODELOS:** R0_MedianaGeral/validation: MAE=195.605, MedAE=143.500, RMSE=250.617, R2=-0.124; R1_MedianaModalidade/validation: MAE=212.166, MedAE=156.000, RMSE=281.324, R2=-0.416; R2_Ridge/validation: MAE=223.339, MedAE=154.725, RMSE=295.709, R2=-0.564; R3_RandomForest/validation: MAE=185.214, MedAE=155.205, RMSE=236.704, R2=-0.002; R0_MedianaGeral/test: MAE=269.690, MedAE=251.500, RMSE=321.636, R2=-0.384; R1_MedianaModalidade/test: MAE=283.939, MedAE=252.000, RMSE=346.511, R2=-0.607; R2_Ridge/test: MAE=273.640, MedAE=231.575, RMSE=338.991, R2=-0.538; R3_RandomForest/test: MAE=255.996, MedAE=260.205, RMSE=304.242, R2=-0.239

**MEDAE/RMSE/R²:** valores por modelo e partição estão na mesma tabela de regressão.

**ROC-AUC, PR-AUC, BRIER SCORE E BALANCED ACCURACY:** C0_ClasseMajoritaria/validation: ROC-AUC=0.500, PR-AUC=0.316, Brier=0.316, BalancedAcc=0.500; C1_ProbabilidadeHistorica/validation: ROC-AUC=0.500, PR-AUC=0.316, Brier=0.217, BalancedAcc=0.500; C2_LogisticRegression/validation: ROC-AUC=0.393, PR-AUC=0.270, Brier=0.245, BalancedAcc=0.500; C3_RandomForest/validation: ROC-AUC=0.294, PR-AUC=0.242, Brier=0.227, BalancedAcc=0.500; C0_ClasseMajoritaria/test: ROC-AUC=0.500, PR-AUC=0.481, Brier=0.481, BalancedAcc=0.500; C1_ProbabilidadeHistorica/test: ROC-AUC=0.500, PR-AUC=0.481, Brier=0.286, BalancedAcc=0.500; C2_LogisticRegression/test: ROC-AUC=0.487, PR-AUC=0.490, Brier=0.302, BalancedAcc=0.507; C3_RandomForest/test: ROC-AUC=0.451, PR-AUC=0.479, Brier=0.289, BalancedAcc=0.500

**GATE P6:** REGRESSÃO: SUPEROU BASELINE; CLASSIFICAÇÃO: INFERIOR.

**RESULTADO CIENTÍFICO:** MVP EXPERIMENTAL DEMONSTRADO, restrito à regressão retrospectiva condicionada. A classificação rápida/demorada foi inferior ao baseline probabilístico. O resultado é condicionado à ocorrência documentada de `EM_EXECUCAO`; não estima entrada em execução para instrumentos novos nem risco municipal.

**LIMITAÇÃO DE SELEÇÃO:** a população só contém instrumentos que posteriormente apresentaram o evento. Eventos longos podem estar sub-representados em coortes recentes; a coorte 2024 foi mantida separada. Datas foram reconstruídas retrospectivamente a partir da extração de 2026.

**APLICABILIDADE OPERACIONAL:** não demonstrada.

**DECISÃO SOBRE O MVP:** MVP EXPERIMENTAL DEMONSTRADO somente para regressão de duração condicionada; classificação sem ganho. Não é produto operacional nem previsão universal.

**PACOTES ANTERIORES:** preservados. **DEPENDÊNCIAS INSTALADAS:** nenhuma. **OPERAÇÕES GIT:** nenhuma.

## Próxima ação

Apresentar o resultado como experimento retrospectivo condicionado. Não integrar ao painel nem aplicar a novos instrumentos sem fonte de observabilidade prospectiva e validação independente.
