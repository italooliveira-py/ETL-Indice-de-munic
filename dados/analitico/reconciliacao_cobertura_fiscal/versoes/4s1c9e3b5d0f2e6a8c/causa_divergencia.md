# Causa da divergência 4S

A matriz 4S não está incorreta. `1.574` (S1/S2) e `1.554` (S3) são `n_any` calculados no subconjunto `split == train`. `273` é `n_all` no mesmo subconjunto. O valor `1.622` foi obtido pela distribuição `distribuicao_completude_instrumentos.csv` da 4S, que agrupou todos os splits e não filtrou treino; 1.622 é o total de instrumentos com cinco indicadores na população completa de 5.359, não no treino. O relatório então apresentou esse total como se fosse treino. A inconsistência é de agregação/relatório, sem alteração de valores, IDs ou matrizes.
