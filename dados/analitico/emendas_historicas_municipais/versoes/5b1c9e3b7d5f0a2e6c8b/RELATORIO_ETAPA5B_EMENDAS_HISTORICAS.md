# Relatório Etapa 5B — Emendas históricas municipais

**RELAÇÕES ANTERIORES LOCALIZADAS:** 1684; 1.115 linhas município-ano; 446 janelas anteriores com contagem não nula.

**RELAÇÕES TERRITORIAIS VALIDADAS:** R1=1684, R2=0, R3=0, R4=0. R1 representa código de beneficiário municipal explícito no artefato; R2–R4 permaneceram separados.

**EMENDAS RECUPERADAS:** 124 IDs distintos e 1684 relações emenda-município.

**DOCUMENTOS FINANCEIROS:** 24662 linhas de execução preservadas; o artefato não fornece chave de documento financeiro para deduplicação documental completa.

**PERÍODOS HISTÓRICOS DISPONÍVEIS:** 2020, 2021, 2022, 2023, 2024, 2025, 2026 nas relações existentes; janelas operacionais município-ano em 2020–2024.

**INDICADORES CRIADOS:** quantidade_emendas_janela_t_3 e quantidade_emendas_janela_anterior; os valores monetários foram preservados como nulos e não convertidos em zero.

**EVENTOS FUTUROS EXCLUÍDOS:** 15833 linhas financeiras posteriores à assinatura foram marcadas como não utilizáveis como preditor PIT; permaneceram somente na tabela documental descritiva. Não houve promoção automática.

**DIVERGÊNCIA DE PERÍODO:** o manifesto da origem declara 2020–2024, mas as relações normalizadas contêm 2020–2026; os exercícios posteriores foram preservados e não foram usados para janelas E3.

**COBERTURA TREINO/VALIDAÇÃO/TESTE:** matriz E3 preserva 3.711/1.023/625 linhas; cobertura por variável está em `cobertura_por_particao.csv`.

**EVIDÊNCIA TEMPORAL:** E0 bloqueado (sem data comprovada), E1/E2 não criados, E3 classificado D (retrospectivo não-PIT).

**TRILHA EXECUTADA:** D/C — reaproveitamento e qualificação de dados existentes, sem nova coleta e sem autorização de uso PIT.

Não houve treinamento, integração CAPAG/SICONFI, alteração do E06, alteração da 4V ou operação Git.
