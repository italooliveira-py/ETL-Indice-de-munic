# Relatório Etapa 5D — Auditoria estatística

## Escopo

Foram auditadas 16 matrizes M0–M7 da Etapa 5C sobre 5.359 instrumentos, mantendo treino, validação e teste do E06. A análise foi descritiva e não treinou modelos.

## Decisão

M0 é referência técnica. M1, M2 e M5 são comparações condicionadas: possuem suporte e cobertura observável no pacote, mas não têm prova completa de disponibilidade point-in-time. M3, M4, M6 e M7 são exploratórios porque incluem SICONFI com evidência D.

## Rótulos

A maturidade lógica de 365 dias foi calculada a partir da assinatura, mas a disponibilidade histórica do rótulo no corte não foi comprovada pelos snapshots disponíveis.

## Limitações

CAPAG e TSE têm cobertura parcial e risco de revisão; SICONFI preserva S1/S2/S3, mas não permite afirmar elegibilidade histórica na data de assinatura. A Etapa 5D não escolhe modelo, não estima métricas e não autoriza treinamento.

## Testes

Foram previstos testes unitários das regras de classificação. `pytest` não foi executado porque não está instalado no ambiente autorizado; checks diretos em Python e verificações de hashes devem ser usados.
