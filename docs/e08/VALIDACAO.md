# Evidências de validação — 09/12/2026

## Modelo e dados

- `python -m e08_temporal`: concluído; mediana por modalidade selecionada; MAE diagnóstico 274,8084 dias, n=595. Resultado não autoriza promoção nem redução do MAE 5X.
- `python -m e08_temporal.coleta --codes 2507507 --publish`: consulta oficial realizada, quatro exercícios completos.
- `python -m e08_temporal.coleta --replay --publish`: reprocessamento sem rede concluído, hashes e agregado reconciliados.
- Hashes do código registrados em `benchmark.json` conferidos contra os fontes finais. Cópia do relatório no Radar idêntica à do ETL.
- Ambiente observado: Python 3.12; numpy 2.2.6, pandas 2.3.1, pyarrow 21.0.0, scikit-learn 1.7.1, LightGBM 4.6.0. Não foi validado um ambiente limpo do conjunto completo de módulos legados.

## Testes automatizados

- ETL: `python -m pytest tests/test_e08_temporal.py -q` — **5 aprovados**. Publicação futura, validade da fotografia, datas impossíveis, purga de rótulos e bootstrap.
- Radar/backend: `python -m pytest tests/test_planning.py -q` — **12 aprovados**. Cenários acumulados, previsões futuras, CAPAG sem efeito fabricado, valores ausentes/NaN/infinito/negativos, lacunas, zero válido, origem temporal, validação de entrada, falha da fonte e integridade do snapshot.
- A suíte completa legada não foi executada; os módulos legados do ETL não foram alterados.
- No ambiente local os testes da API usaram FastAPI 0.136.1/httpx 0.28.1; os requisitos de produção já versionados do Radar foram preservados. Homologar também no ambiente fixado de produção antes do deploy.

## Compatibilidade das rotas existentes

Comparação pontual com `backend/app/main.py` do commit anterior `f3df4cc` do Radar, carregado em aplicação de teste separada, com os mesmos arquivos locais: **13 respostas HTTP 200 idênticas**.

Rotas/recortes: health, catálogo, fiscal estadual/João Pessoa, administrativo estadual/João Pessoa, modelo estadual/João Pessoa/validação/convênio/busca de instrumento/página 2 e transições de João Pessoa. A comparação não envolveu chamadas externas de orçamento nem certifica todas as combinações de filtros possíveis.

## Frontend

- `npm run typecheck`: aprovado.
- `npm run build`: concluído com código de saída 0. A build final usa o backend padrão `http://127.0.0.1:8000`; a homologação no navegador usou build separada apontando para a API de teste em 8001.
- `git diff --check`: sem erros nos dois repositórios.
- `next-env.d.ts`, regenerado pelo Next durante as builds, foi restaurado ao conteúdo original. Configuração global e CSS não foram alterados.

## Conferência no navegador

Aplicação local: `/modelo` abriu; auditoria exibida; resultados 5X preservados. Selecionado João Pessoa, aplicados receita adicional +5%, despesa paga −5% e hipótese CAPAG A+; tabelas 2026–2028 recalculadas e aviso de efeito CAPAG não estimável conferido. Captura visual inspecionada, com formulário e avisos legíveis. Navegação em diagnóstico fiscal, espera administrativa e execução orçamentária conferida. Não foi feita validação visual específica de todos os tamanhos de tela.

Os servidores de teste iniciados para essa conferência foram encerrados. Servidores que já estavam em execução nas portas usuais não foram encerrados pela revisão. Não houve deploy, commit, push, merge ou troca de branch.
