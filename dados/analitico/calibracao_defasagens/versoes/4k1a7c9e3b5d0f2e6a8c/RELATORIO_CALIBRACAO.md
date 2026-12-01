# Relatório de calibração — Etapa 4K

## A. Defasagens observadas

Foram processados 5.196 extratos SICONFI: 1.331 DCA e 3.865 RGF. Todos possuem `data_status` e período suficiente para um fim de período derivado. Não existem, nesta fonte local, datas separadas de entrega, homologação ou publicação.

| Fonte | Indicador | Observações | Mediana | P75 | P90 | P95 | Cobertura de datas |
|---|---|---:|---:|---:|---:|---:|---:|
| SICONFI | DCA — `data_status - fim_periodo` | 1.331 | 120 | 126 | 150 | 207 | 100% |
| SICONFI | RGF — `data_status - fim_periodo` | 3.865 | 29 | 37 | 114 | 144 | 100% |

Esses números descrevem um evento de status. Não são evidência de publicação pública. Não houve lag negativo nos pares calculados. O RREO não aparece nos extratos locais processados.

## B. Regras propostas

| Fonte | Variável | Mínima | Intermediária | Conservadora | Evidência |
|---|---|---|---|---|---|
| SICONFI | valores fiscais | não promovida | não promovida | não promovida | sem valores/versionamento |
| CAPAG | classificação | não promovida | não promovida | não promovida | datas CKAN indeterminadas |
| TSE | resultado municipal | bloqueada | bloqueada | bloqueada | resultados não recuperados |
| PNCP | contratação | bloqueada | bloqueada | bloqueada | sem amostra histórica local |

As regras S1–S3 foram registradas como cenários, mas nenhuma foi promovida para matriz estatística. Nenhuma regra foi calibrada pelo alvo.

## C. Cobertura potencial

Para as fontes complementares com valor histórico elegível, a cobertura observada nesta execução é zero em S0, S1, S2 e S3. Isso significa ausência de valor/versão temporalmente elegível, não zero no fenômeno econômico.

A população E06 foi lida sem alteração: 5.359 instrumentos, nas partições já publicadas de treino, validação e teste. A cobertura complementar calibrada permanece 0/5.359 (0%).

## D. Validação

Não foi possível validar proxies contra datas reais de publicação. A validação é inconclusiva para CAPAG, TSE e PNCP. Para SICONFI, `data_status` não é tratado como publicação. O risco de antecipação indevida não é mensurável sem uma data observada semanticamente compatível.

## E. Fontes sem valores

- SICONFI: há eventos de extrato, mas não valores fiscais históricos versionados.
- CAPAG: há classificações e componentes locais, mas falta disponibilidade pública original comprovada.
- TSE: faltam resultados municipais completos locais.
- PNCP: não há amostra histórica persistida.
- Emendas/Transferegov: permanecem fora da calibração nova nesta execução; o pacote E06 não foi alterado.

## F. Recomendações

1. Recuperar primeiro snapshots de valores SICONFI e histórico PNCP em amostras pequenas.
2. Obter evidência datada de publicação/revisão CAPAG antes de qualquer cenário B.
3. Manter o mecanismo genérico, mas não gerar matriz experimental até existir valor e relógio compatíveis.

## G. Estado

Não houve treinamento, alteração de rótulo/partição, commit, push, merge, reset, rebase, clean ou fetch.
