# Etapa 2B — Auditoria da disponibilidade temporal das emendas

## A. Diagnóstico temporal

A versão `d545c0e8c00c957e2763` contém 1.684 relações verificáveis emenda–município e 124 identificadores de emenda distintos. Nenhuma dessas relações possui data de publicação, cadastro, atualização do registro ou primeira observação histórica.

Os campos disponíveis são `ano_plano_acao`, identificadores da cadeia e datas de emissão/pagamento. Datas de emissão e pagamento são eventos de execução; não comprovam quando a existência da emenda estava disponível para um preditor histórico.

O recurso oficial do Tesouro possui metadados de criação em 12/06/2023, atualização em 04/11/2026, início dos dados em janeiro de 2015 e frequência mensal. Isso prova a disponibilidade do arquivo como conjunto, não a disponibilidade histórica de cada registro. [Dataset oficial do Tesouro](https://www.tesourotransparente.gov.br/ckan/dataset/emendas-parlamentares-individuais-e-de-bancada), [recurso CSV oficial](https://www.tesourotransparente.gov.br/ckan/dataset/emendas-parlamentares-individuais-e-de-bancada/resource/66d69917-a5d8-4500-b4b2-ef1f5d062430).

## B. Matriz de cobertura

| Modalidade | Ano | Emendas identificadas | Com data de disponibilidade | Sem data | Municípios | Confiança |
|---|---:|---:|---:|---:|---:|---|
| Transferegov especial | 2020 | 3 | 0 | 3 | 17 | baixa para point-in-time |
| Transferegov especial | 2021 | 8 | 0 | 8 | 66 | baixa para point-in-time |
| Transferegov especial | 2022 | 12 | 0 | 12 | 121 | baixa para point-in-time |
| Transferegov especial | 2023 | 52 | 0 | 52 | 192 | baixa para point-in-time |
| Transferegov especial | 2024 | 15 | 0 | 15 | 206 | baixa para point-in-time |

O CSV oficial do Tesouro contém pagamentos/ordens bancárias com datas convertíveis e cobertura PB relevante, mas não contém `numero_emenda` estável. Por isso seus registros não foram usados para contar emendas; são evidência de execução financeira, não de disponibilidade do identificador.

As cinco linhas município-ano sem sinalização de disponibilidade na Entrega 2 correspondem ao município `2510204`, sem emendas identificadas nas janelas. Isso não prova ausência histórica de emendas; apenas ausência no artefato observado.

## C. Evidências

Foram preservados em `dados/bruto/emendas_temporais_auditoria/originais/`:

- CSV oficial de emendas do Tesouro, 70.392.139 bytes, SHA-256 `84c20f0de6e51e8b41168d7b47666d0d31a58c8558c92b9a7efdae6650efaae7`.
- PDF oficial de metadados, SHA-256 `c4729af11789bdbfd1461df76ddda3745021839f71f452d4a483b53792a96357`.
- Manifesto com URLs e hashes.

O CSV tem a coluna `Data` da ordem bancária/repasse, `Ano`, `Mês`, `OB`, município e valor. Não possui data de publicação/cadastro da emenda nem chave equivalente ao `numero_emenda` do Transferegov especial.

## D. Regras de elegibilidade

- Classe A: identificador, município, ano e data de disponibilidade comprovada até o corte. Resultado: 0 relações.
- Classe B: identificador, município e ano válidos, mas sem data de disponibilidade comprovada. Resultado: 1.684 relações; 124 emendas distintas.
- Classe C: inconsistência de identificador, ano ou município. Resultado: 0 na tabela normalizada; 3.695 linhas brutas sem `numero_emenda` foram mantidas fora da contagem como não verificáveis.

Nenhuma data foi criada a partir do ano da emenda, da data de extração ou da data de atualização do arquivo.

## E. Versão analítica

Foi criado o namespace isolado:

`dados/analitico/auditoria_emendas_disponibilidade/versoes/9e2b93537bfd713d51f6/`

Artefatos:

- `emendas_elegibilidade.parquet` — 1.684 relações classificadas.
- `matriz_cobertura_temporal.parquet` — 10 linhas, por modalidade e ano.
- `tesouro_pagamentos_pb.parquet` — 15.439 pagamentos PB normalizados.
- `evidencias_fontes.csv`.
- `manifesto.json` com hashes e cardinalidades.

## F. Testes

- Testes novos da Etapa 2B: 2/2 aprovados.
- Testes da Entrega 2 e regressões relevantes: 52/52 aprovados anteriormente.
- O hash dos artefatos `d545c0e8c00c957e2763` foi preservado; nenhum arquivo existente foi sobrescrito.

## G. Recomendação metodológica

Excluir temporariamente a contagem de emendas do primeiro benchmark point-in-time. Mantê-la em análise descritiva retrospectiva e em análise de sensibilidade claramente rotulada.

Uma inclusão futura exigirá snapshots históricos do recurso ou um campo comprovável de publicação/disponibilidade por registro. Usar apenas `[t-4,t-1]` não resolve o problema, pois continua sem provar quando cada registro se tornou observável.

## H. Checkpoint

**DATAS HISTÓRICAS VERIFICÁVEIS:** NÃO

**EMENDAS APTAS PARA ESTIMAÇÃO:** NÃO

**EMENDAS APTAS PARA DESCRIÇÃO:** SIM

**COBERTURA POINT-IN-TIME:** 0/1.684 relações, 0/124 emendas distintas; 0% comprovado.

**RECOMENDAÇÃO:** excluir temporariamente do primeiro benchmark point-in-time; manter para descrição e sensibilidade retrospectiva.

**PRONTO PARA ENTREGA 3:** CONDICIONADO

A Entrega 3 pode preparar bases sem emendas no modelo principal, mantendo o indicador como campo descritivo separado.
