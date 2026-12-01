# Checkpoint de Continuidade — Etapa 4Q

- Namespace: `dados/analitico/qualificacao_expansao_siconfi/versoes/4q1a7c9e3b5d0f2e6a8c/`.
- Reconciliação 4P: 408 consultas, 407 observações; causa única documentada em `reconciliacao_408_407.csv`.
- Demanda: calculada para município × exercício 2015/2016 × instrumentos potencialmente beneficiados sem usar Y para seleção.
- POC: 20 municípios, 40 consultas, 40 HTTP 200, 25.189 itens brutos.
- Matrizes: S1/S2/S3 com 5.359 IDs e alvo/partições preservados.
- Treinamento: não executado.
- Pacotes anteriores e E06: preservados.
- Git: nenhuma operação executada.

## Gates

- Hashes e integridade: aprovados pelo `checksums.sha256`.
- Rubricas: contas-raiz documentadas; sem dupla contagem.
- Saldos/fluxos: caixa classificado como estoque em 31/12; receitas/despesas/restos como fluxos ou inscrições anuais.
- Seleção temporal: as-of aplicada em S1/S2/S3; nenhuma observação posterior à assinatura foi selecionada.
- Nulos: mantidos como nulos.
- Cardinalidade: 5.359 instrumentos por matriz, sem IDs duplicados.
- E06: verificador 4H permanece aprovado e não foi alterado.
- Pytest: não executado por ausência do pacote; verificações independentes executadas.

## Bloqueios e continuidade

A expansão não deve ser declarada nacionalmente qualificada: a POC cobre somente 20 municípios e as datas de disponibilidade são proxies. Próximo passo seguro é a revisão contábil da POC 2015–2016 e autorização explícita para ampliar aos demais municípios. Não coletar 2008–2014 automaticamente.
