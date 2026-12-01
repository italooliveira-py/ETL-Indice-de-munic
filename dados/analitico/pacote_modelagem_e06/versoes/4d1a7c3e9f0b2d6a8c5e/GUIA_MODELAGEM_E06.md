# Guia para modelagem

Carregue as três partições por caminho relativo, use `y_1_sem_desembolso_365` como alvo e mantenha os identificadores fora do conjunto de atributos. Faça qualquer imputação, codificação e seleção usando apenas o treino; validação e teste são intocados.

O benchmark deve começar por prevalência/classe majoritária e comparar modelos com a mesma população e partição. A equipe pode avaliar regressão logística, árvore e ensemble, além de calibração, limiar e custo de erro. Validação cruzada, quando usada, deve ocorrer apenas dentro do treino. Não use campos proibidos nem dados censurados como rótulos.
