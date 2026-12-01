# Relatório Etapa 5D.1 — Revisão temporal dirigida

## Escopo

A auditoria usou exclusivamente a versão 5D `5d5a9e3b7d5f0c2e6a8b`, 5C, 4V real `4v1a7c9e3b5d0f2e6a8c`, 4S e 5A. Foram preservados 5.359 instrumentos, 223 municípios, splits, alvo e censurados. Nenhuma matriz foi corrigida ou duplicada.

## D do SICONFI

As cinco variáveis SICONFI mantêm classificação original D. A tipologia auxiliar aplicada às 37436 observações não nulas foi D-SEM-PROVA: a primeira homologação e versões históricas não estão comprovadas localmente, mas não foi demonstrado evento posterior observado. D-FUTURO, D-PROVENIÊNCIA, D-CONTRADIÇÃO e D-OUTRO ficaram com zero observações nesta evidência local.

## Fiscal

No treino: S1: união=1576, interseção=718, cinco=273, CAPAG+cinco=273; S2: união=1576, interseção=718, cinco=273, CAPAG+cinco=273; S3: união=1556, interseção=718, cinco=273, CAPAG+cinco=273. A identidade união = CAPAG + SICONFI − interseção foi verificada por cenário e partição. S1/S2/S3 não foram recalibrados. A sensibilidade SICONFI é condicionada e não-PIT; o uso principal permanece bloqueado.

## TSE, CAPAG e contratos

M1-T0, M1-T1 e M1-T0T1 são candidatos condicionados separados. M2 é condicionado por 720 instrumentos no treino e pela disponibilidade temporal parcial. M5 exige comparação direta M2 × M5; a C5 da 5D preservava M1 × M5, divergência documentada sem alterar 5C.

## Rótulos

A maturidade lógica de 365 dias é distinguida da disponibilidade historicamente comprovada. Os cortes são retrospectivos cronológicos; não são simulação as-of estrita.

## Resultado

C1, C2 e C5 são candidatos condicionados (categoria B). C3, C4, C6, C7 e C8 são apenas sensibilidade retrospectiva (categoria C). SICONFI como experimento principal é bloqueado; a sensibilidade não-PIT permanece separada. Treinamento, coleta adicional, instalação e Git não foram executados.
