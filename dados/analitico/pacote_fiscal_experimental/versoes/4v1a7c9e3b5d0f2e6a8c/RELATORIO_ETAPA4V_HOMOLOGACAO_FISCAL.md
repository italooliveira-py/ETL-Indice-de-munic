# Relatório Etapa 4V — Homologação fiscal

## Decisão

**PACOTE FISCAL:** homologado condicionalmente.

Integridade técnica aprovada; validade temporal histórica parcial. O pacote é experimental retrospectivo e não declara disponibilidade PIT comprovada.

## Contratos F0–F3

F0, F1, F2 e F3: integridade técnica aprovada, validade temporal parcial, decisão condicionada, treinamento não autorizado.

## Cobertura S1/S2/S3

Treino: S1 `1.574/273/718`, S2 `1.574/273/718`, S3 `1.554/273/718` — algum SICONFI/cinco SICONFI/CAPAG+SICONFI.

Validação: 1.023 instrumentos por cenário, 828 com cinco indicadores e 217 municípios com cobertura SICONFI.

Teste: 625 instrumentos por cenário, 521 com cinco indicadores e 196 municípios com cobertura SICONFI.

## Variáveis

Qualificadas estruturalmente: as cinco variáveis contábeis SICONFI, classificação CAPAG e proxies CAPAG categóricas com cobertura observada.

Condicionadas temporalmente: todas as variáveis fiscais, os componentes numéricos CAPAG sem valores nas matrizes atuais, `data_disponibilidade_estimada`, `idade_dias_siconfi`, níveis SICONFI/CAPAG e qualquer uso como preditor point-in-time, devido à ausência de primeira homologação e versões históricas comprovadas. A ausência de valores atuais não é tratada como prova de inexistência histórica.

## Riscos e reprodutibilidade

O risco de revisão está documentado. As comparações em população comum estão preparadas por hashes de conjuntos de IDs. E06, partições, alvo, censurados e matrizes S1/S2/S3 foram preservados.

## Desfecho

**DISPONIBILIDADE PIT:** parcial.

**FRENTE AUTOMATIZADA CAPAG/SICONFI:** encerrada.

**REABERTURA:** somente mediante nova evidência oficial concreta ou falha técnica identificada.

**PRÓXIMA ETAPA:** revisão humana do termo e eventual planejamento estatístico separado; nenhum treinamento automático nesta etapa.

Fontes: [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/) e [CAPAG — Tesouro Transparente](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag).
