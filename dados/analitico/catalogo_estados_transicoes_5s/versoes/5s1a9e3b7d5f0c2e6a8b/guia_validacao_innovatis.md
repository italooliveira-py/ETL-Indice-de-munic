# Guia de validação com a Innovatis — Etapa 5S

## Objetivo

Este pacote descreve os 29 estados administrativos observados no histórico de 5601 instrumentos e as sucessões temporais efetivamente demonstráveis. Ele não afirma que qualquer estado seja espera, impedimento, inatividade ou risco.

## Como revisar

1. Conferir a denominação original e a definição documental da 5M em `catalogo_29_estados.csv`.
2. Para cada estado, responder a ficha em `ficha_validacao_innovatis.csv`; todas as respostas foram deixadas como `A validar com especialista`.
3. Distinguir sucessões observadas de etapas obrigatórias do fluxo.
4. Revisar especialmente os grupos com estados distintos na mesma data. Esses casos permanecem ambíguos e não foram ordenados por `source_row`.
5. Não interpretar durações completas como período de espera da Innovatis sem validação operacional.

## Reconciliação temporal

- Pares de referência 5L: 148966.
- Empates entre estados distintos na referência 5L: 35018; reconstrução direta: 35018.
- Repetições do mesmo estado na mesma data: 14473.
- Mudanças efetivas reconstruídas: 36300.
- Intervalos completos de duração: 36300.

## Restrições de uso

Não selecionar estados relevantes, não atribuir pesos, não construir índice de risco, não redefinir alvo e não treinar modelos com este pacote. A validação semântica e operacional depende do especialista da Innovatis.
