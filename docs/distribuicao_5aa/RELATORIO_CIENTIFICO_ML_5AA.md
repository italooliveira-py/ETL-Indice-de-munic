# Relatório científico ML — Etapa 5AA

## Problema e alvo

O alvo é o número de dias entre a assinatura do instrumento federal e a
primeira observação subsequente de `EM_EXECUCAO`, condicionado à existência de
transição elegível observada. Não é tempo de pagamento, início físico,
conclusão, duração total ou probabilidade de atingir o estado.

## Dados e desenho

A matriz 5P possui 4.242 instrumentos elegíveis: 2.700 em treino, 947 em
validação e 595 em teste. O universo administrativo 5V possui 5.601
instrumentos. Os preditores admissíveis na assinatura são modalidade, código
IBGE e ano da assinatura; o modelo M2 remove somente o código IBGE.

O modelo histórico M1 usa modalidade, `codigo_ibge` e `ano_assinatura`. M2 usa
modalidade e ano. Ambos aplicam `log1p` ao alvo, Random Forest e inversão única
com `expm1`. A comparação 5Y teve MAE de validação M1 171,30 dias e M2 168,43
dias; o intervalo agrupado por município incluiu zero, portanto o ganho do M2
é inconclusivo. M2 é apenas candidato experimental.

## Resultados e independência

O arquivo `resultados/metricas_5aa.json` contém métricas e denominadores. A
validação é usada na seleção 5Y; o teste 2022–2023 foi reutilizado e permanece
descritivo. A reprodução 5X usa M1 porque o modelo persistido `S4` corresponde
às previsões com IBGE. Ela não é misturada ao replay M2.

## PIT, censura e generalização

`resultados/auditoria_pit.parquet` preserva a classificação PIT-A dos três
preditores. A população fora da matriz elegível é auditada em
`auditoria_censura.json`; sua exclusão limita a interpretação à população com
transição observada. Não foi criada uma regressão de sobrevivência para
substituir o modelo histórico.

Não existe período posterior independente com maturidade homologada suficiente
para declarar validação prospectiva. O replay usa validação/teste fora do treino
para demonstração, mas não é validação prospectiva real.

## Incerteza

Não foram fabricados intervalos. `cenario_otimista_dias`,
`cenario_neutro_dias` e `cenario_pessimista_dias` permanecem nulos até uma
calibração temporal independente.
