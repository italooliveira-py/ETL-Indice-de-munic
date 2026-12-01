# Checkpoint de continuidade — Etapa 4J

**Status:** diagnóstico concluído; integração histórica condicionada à recuperação de evidência temporal.

**Preservação:** E06 permanece íntegro e não foi modificado. Não houve commit, push, merge, rebase, reset, clean ou fetch.

**Achado central:** os timestamps `created`/`modified` do CKAN foram preservados como metadados, mas classificados como `indeterminado`. A POC as-of CAPAG retornou zero linhas válidas, evitando vazamento temporal.

**Artefatos:**

- Namespace: `dados/analitico/recuperacao_historica/versoes/4j1a7c9e3b5d0f2e6a8c/`.
- Relatório: `docs/ETAPA_4J_RECUPERACAO_HISTORICA.md`.
- Código e testes: `src/etl_municipal/analitico/recuperacao_historica.py` e `tests/analitico/test_recuperacao_historica.py`.

**Bloqueios objetivos:**

1. CAPAG: falta prova independente da primeira disponibilidade de cada recurso/revisão.
2. TSE: faltam datasets municipais completos com calendário e evidência de publicação.
3. PNCP: falta POC dos endpoints históricos e caracterização do conteúdo retornado.
4. SICONFI: faltam snapshots de valores, não apenas extratos de entrega.
5. Transferegov: falta provar que `valor_global_assinatura` representa histórico original.

**Próxima ação autorizável:** recuperar uma fonte por vez, preservando arquivo bruto, URL, data observada, hash, descrição oficial e regra de disponibilidade. Reexecutar a seleção as-of somente após a evidência passar pelo classificador bitemporal.
