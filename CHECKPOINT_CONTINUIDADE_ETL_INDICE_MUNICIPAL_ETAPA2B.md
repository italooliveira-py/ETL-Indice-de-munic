# CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA2B

- Branch: `feature/transferegov-historico-execucao`
- Commit de referência: `20eae22`
- CAPAG: `04ecd89636b8fd9832d7`
- Execução/emendas preservada: `d545c0e8c00c957e2763`
- Auditoria 2B: `9e2b93537bfd713d51f6`
- Ambiente: Python 3.12 x64

## Estado

- 1.684 relações emenda–município classificadas como B.
- 124 emendas distintas, nenhuma com data de disponibilidade comprovada.
- 3.695 linhas brutas sem chave estável não foram contadas.
- Fonte Tesouro complementar auditada: pagamentos com data, mas sem chave de emenda e sem disponibilidade do registro.
- 5 linhas município-ano sem emendas observadas não foram tratadas como ausência histórica comprovada.

## Decisão

Emendas permanecem aptas apenas para descrição retrospectiva e sensibilidade. Não entram no primeiro benchmark point-in-time.

**DATAS HISTÓRICAS VERIFICÁVEIS:** NÃO

**EMENDAS APTAS PARA ESTIMAÇÃO:** NÃO

**EMENDAS APTAS PARA DESCRIÇÃO:** SIM

**COBERTURA POINT-IN-TIME:** 0% comprovado, denominador 1.684 relações e 124 IDs distintos.

**RECOMENDAÇÃO:** excluir temporariamente do benchmark point-in-time.

**PRONTO PARA ENTREGA 3:** CONDICIONADO

Próximo passo: autorizar a Entrega 3 com emendas fora do modelo principal ou obter snapshots históricos adicionais antes da integração estatística.

Nenhum commit, push, merge, rebase, reset, clean ou fetch foi executado.
