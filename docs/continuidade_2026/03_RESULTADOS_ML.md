# Resultados de Machine Learning e interpretação

## E06

O pacote E06 rastreia um benchmark de execução de instrumentos com 5.359 instrumentos maduros, 242 censurados e partições treino/validação/teste. O pacote está rastreado no HEAD e deve permanecer intacto.

## Etapas 5O–5Q

- 5O: decisão NO-GO para prever ocorrência de `EM_EXECUCAO` em horizontes fixos na população completa, porque negativos e censuras não estavam suficientemente validados no desenho estudado.
- 5P: primeiro experimento supervisionado de duração administrativa.
- 5Q: melhor resultado conhecido no histórico atual: `S4_RandomForest_log1p`, com alvo de duração entre assinatura e primeira entrada posterior em `EM_EXECUCAO`, condicionado aos instrumentos com entrada observada.
- População modelada na 5Q: 4.242 instrumentos.
- MAE no teste cronológico reutilizado: 227,914 dias.
- Melhoria reportada: aproximadamente 11% contra a Random Forest anterior e 15,5% contra o baseline geral.

Esses números são resultados experimentais condicionados. Não representam risco geral de execução, pontualidade financeira, duração de novos projetos, causalidade ou previsão operacional validada. O teste utilizado é identificado como reutilizado e não deve ser apresentado como validação temporal independente.

O arquivo de referência é `dados/analitico/diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b/RELATORIO_ETAPA5Q_DIAGNOSTICO_MAE.md`.
