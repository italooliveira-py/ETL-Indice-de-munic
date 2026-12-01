# CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ENTREGA2

- Branch: `feature/transferegov-historico-execucao`
- Commit de referência: `20eae22`
- Versão temporal de origem: `95534890b62018db9922`
- Versão CAPAG preservada: `04ecd89636b8fd9832d7`
- Versão Entrega 2: `d545c0e8c00c957e2763`
- Ambiente: Python 3.12 x64

## Arquivos criados

- `src/etl_municipal/analitico/emendas_temporais.py`
- `config/emendas_transferegov.v0.json`
- `tests/test_emendas_temporais.py`
- `dados/analitico/execucao_emendas/versoes/d545c0e8c00c957e2763/`
- `docs/RELATORIO_ENTREGA2_EMENDAS_PAGAMENTOS.md`

## Indicadores

- 24.662 instrumento-ano com pagamentos observados por corte.
- 22.772 instrumentos maduros.
- 1.684 relações verificáveis emenda–beneficiário.
- 124 emendas oficiais distintas.
- 1.115 linhas município-ano de janelas e cobertura.
- Janelas `[t-3,t]` e `[t-4,t-1]` produzidas.

## Estado técnico

**HISTÓRICO DE PAGAMENTO:** VALIDADO

**EMENDAS DE QUATRO ANOS:** PARCIAL

**VAZAMENTO TEMPORAL:** INCONCLUSIVO para emendas; não identificado para pagamentos

**PRONTO PARA ENTREGA 3:** CONDICIONADO

**PRÓXIMA AÇÃO RECOMENDADA:** obter e validar a data efetiva de disponibilidade das emendas; depois autorizar a Entrega 3 para associação com CAPAG/SICONFI e diagnósticos estatísticos.

Nenhum commit, push, merge, rebase, reset, clean ou fetch foi executado. Nenhuma versão anterior foi removida ou sobrescrita.
