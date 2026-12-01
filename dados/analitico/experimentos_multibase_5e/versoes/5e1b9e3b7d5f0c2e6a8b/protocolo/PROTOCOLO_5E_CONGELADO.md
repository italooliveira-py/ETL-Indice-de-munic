# PROTOCOLO 5E CONGELADO

## Escopo

Executar E1-E6 com TSE/CAPAG e, somente após o congelamento dos relatórios principais, S-E1-S-E4 como sensibilidade SICONFI não-PIT. Não há aprovação de produção.

## Contratos

E1 M0 x M1-T0; E2 M0 x M1-T1; E3 M0 x M1-T0T1; E4 M0 x M2; E5/C5a M1 x M5; E6/C5b M2 x M5. A trilha SICONFI usa S-E1 M0 x M3, S-E2 M0 x M4, S-E3 M3 x M6 e S-E4 M4 x M7 para S1, S2 e S3.

## Populações

P1 integral com ausências para TSE e C5a; P2 com CAPAG disponível para E4/E6/C5b; P3 casos completos fiscais para SICONFI. Os mesmos IDs são usados nos dois lados de cada comparação dentro de cada split. Não há seleção por validação ou teste.

## Variáveis e ausência

E06 usa os sete preditores Transferegov. T0, T1 e CAPAG são acrescentados conforme contrato. SICONFI permanece separado. IDs, alvo, datas de previsão, data de disponibilidade, nível de evidência, cenário, hashes e metadados de proveniência nunca entram em X. Imputação numérica mediana, categórica moda, codificação one-hot e padronização numérica são ajustadas apenas no treino. Ausências fiscais não são zeros.

## Algoritmos e orçamento

B0 prevalência e B1 taxa por modalidade. B2 é regressão logística do contrato-base. Modelos supervisionados: regressão logística regularizada (C=1, liblinear, max_iter=1000) e Random Forest (200 árvores, min_samples_leaf=5, class_weight=balanced_subsample, n_jobs=1). Sementes: 42 e 2025. Não há busca de hiperparâmetros, seleção supervisionada ou calibração aprendida.

## Validação e métricas

Treino 2008-2019; validação 2020-2021; teste 2022-2023. ROC-AUC, PR-AUC, Brier, Brier Skill contra B0, prevalência e erro de calibração por bins. Deltas são complementar menos base para ROC/PR e base menos complementar para Brier. Bootstrap agrupado por município usa 100 repetições quando as duas classes estão presentes.

## Regras de encerramento

O teste não decide variáveis, população, algoritmo, hiperparâmetros, imputação ou validade temporal. O teste E06 já foi reutilizado e não é independente. SICONFI não pode ser promovido ao principal. Transformações e resultados são registrados por experimento, algoritmo, seed, split e população.
