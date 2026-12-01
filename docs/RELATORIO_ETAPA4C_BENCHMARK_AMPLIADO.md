# Relatório — Etapa 4C: correção controlada dos snapshots

## A. Diagnóstico da seleção anterior

O benchmark 4A consolidava `instrumentos.parquet` ordenando por `nr_convenio`, `data_assinatura` e `data_corte`, mantendo o primeiro registro. Esse registro era adequado para a fotografia inicial, mas não para determinar o desfecho final observado até 31/12/2024. Instrumentos de origem 2020–2023 apareciam como censurados no primeiro corte mesmo possuindo snapshots posteriores maduros.

## B. Regra corrigida

A nova camada experimental filtra snapshots com `data_corte <= 31/12/2024` e mantém o último snapshot por `nr_convenio`. A data de previsão continua sendo `data_assinatura`; ela não é substituída pela data do snapshot. Os preditores são reassociados da reconciliação point-in-time e permanecem congelados na origem. O snapshot final serve somente para observar maturidade e desfecho.

## C. População ampliada

- Instrumentos únicos: 5.601.
- Maduros: 5.359.
- Censurados: 242.
- Y=1: 4.315.
- Y=0: 1.044.
- Municípios: 223.
- Expansão sobre 4A: 1.648 maduros.
- Coorte 2024: 242 censurados, fora da classificação binária.

Não houve alteração do contrato de 365 dias nem imputação de eventos.

## D. Partições

- Treino: 2008–2019, 3.711 instrumentos, 2.840 Y=1 e 871 Y=0.
- Validação: 2020–2021, 1.023 instrumentos, 955 Y=1 e 68 Y=0.
- Teste: 2022–2023, 625 instrumentos, 520 Y=1 e 105 Y=0.
- 2024: censurada e excluída da classificação.

Não há duplicidade de instrumento entre partições. O desenho é válido como candidato, sujeito à verificação final da observabilidade e do embargo de 365 dias antes de novo treinamento.

## E. Preditores

M0 contém a população madura e o desfecho. M1 acrescenta controles e histórico anterior Transferegov. M2 contém os mesmos instrumentos da interseção CAPAG e M1. SICONFI, Índice Fiscal, emendas, PNCP e TSE permanecem fora.

## F. CAPAG

A cobertura CAPAG continua em 720 instrumentos e 204 municípios, concentrada nas coortes 2018–2019. A matriz M2 tem 720 linhas, todas no bloco de treino do split ampliado; não possui validação ou teste CAPAG independente. Portanto, CAPAG continua restrita e não deve ser tratada como benchmark ampliado completo.

## G. Testes

Os testes da nova regra cobrem seleção do último snapshot, exclusão de snapshots posteriores ao limite e classificação da coorte 2024. As regressões anteriores continuam preservadas; nenhum modelo foi treinado nesta etapa.

## H. Arquivos criados

Namespace: `dados/analitico/benchmark_ampliado/versoes/4c5e7a1b3d9f0c2e6a8b/`.

Inclui população corrigida, maduros, censurados, matrizes M0/M1/M2, partições, cobertura, comparação 4A/4C, dicionário e manifesto com hashes. Módulo: `src/etl_municipal/analitico/benchmark_ampliado.py`.

## I. Pendências

- **P0:** nenhuma quebra de contrato; revisar a nova seleção antes de treinamento.
- **P1:** confirmar observabilidade/embargo e autorizar novo benchmark com 2008–2019/2020–2021/2022–2023.
- **P1:** manter CAPAG como experimento restrito por ausência de coortes posteriores elegíveis.
- **P2:** análises de sobrevivência e agregação município-ano.

## J. Checkpoint

**SNAPSHOT CORRIGIDO:** SIM

**INSTRUMENTOS MADUROS:** 5.359

**INSTRUMENTOS CENSURADOS:** 242

**DESFECHO 365 DIAS:** VALIDADO

**PREDITORES POINT-IN-TIME:** PARCIAIS

**SPLITS TEMPORAIS:** CONDICIONADOS

**CAPAG NO BENCHMARK AMPLIADO:** RESTRITA

**PRONTO PARA NOVO BENCHMARK:** CONDICIONADO

**PRÓXIMA AÇÃO RECOMENDADA:** revisar e aprovar a população 4C; depois executar novo benchmark somente com os splits ampliados e sem incluir a coorte 2024.
