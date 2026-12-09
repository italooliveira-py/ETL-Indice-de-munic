# Verificação da implementação financeira — 09/12/2026

## Coleta e qualidade

Os cinco ZIPs oficiais foram baixados por HTTPS e lidos integralmente. Datas dos membros em 09/12/2026, carga às 06:31:17, corte analítico em 08/12/2026. O manifesto registra bytes, SHA-256, nomes dos membros, contagem nacional e recorte municipal. Os recortes foram conferidos novamente por hash antes do treino. ZIPs nacionais estão em cache ignorado; os Parquets retidos de propostas excluem contas bancárias e endereços.

Resultados da conciliação: 6.306 instrumentos, 6.286 aceitos, 20 excluídos por falta/ambiguidade de terminalidade ou recebimento após terminal. Na população aceita, 4.689 primeiros desembolsos, 869 terminais sem pagamento e 728 sem nenhum dos dois eventos. Conciliação se refere aos registros oficiais, não a extratos bancários.

## Treinamento e reprodução

Foram executados os candidatos referência por modalidade, logística mensal e LightGBM mensal, com o mesmo contrato de dados e origens temporais. O resultado negativo de ganho incremental foi mantido: referência selecionada, Brier skill zero contra ela. O MAE secundário de 185,2 dias usa 249 recebidos com medianas identificadas e não é comparável ao antigo MAE administrativo.

O ambiente completo de treinamento foi instalado do zero em `.validation/primeiro_recurso_ml`, usando `requirements-primeiro-recurso-lock.txt`. A execução independente usou os Parquets congelados, sem nova coleta, e escreveu em `.validation/primeiro_recurso_reproducao`. O arquivo `financeiro.json` reproduzido foi **idêntico byte a byte** ao de `dados/modelagem/primeiro_recurso/v1` e ao publicado no Radar. Métricas, seleção, curvas e dados de entrada reconciliaram. `pip check`: sem dependências quebradas.

Hashes dos fontes e dos Parquets declarados no JSON foram conferidos contra os arquivos finais. Código/ambiente próprios foram registrados; não houve desserialização de modelo de terceiros.

## Testes de ETL/modelo

18 testes direcionados aprovados: 13 em `tests/test_primeiro_recurso.py` e 5 em `tests/test_e08_temporal.py`. Também aprovados no ambiente limpo. Cobrem ausência sem prova de cobertura, agregado ausente versus zero, pagamento anterior à assinatura, totais divergentes, estados terminais, datas simultâneas, meses incompletos, eventos futuros no treino, histórico anterior à assinatura, duplicações, conservação de probabilidade e condicionamento correto sobre espera sem nenhum evento.

Não foi executada toda a suíte de módulos legados; os coletores/modelos legados não foram modificados.

## Testes do backend

20 testes direcionados aprovados: 8 de contrato/artefato financeiro e 12 do planejamento anterior. A mesma suíte passou em ambiente isolado instalado a partir de `backend/requirements-test.txt`, com as versões de produção já fixadas: FastAPI 0.165.2, DuckDB 2.0.1, Uvicorn 0.55.0. O conjunto completo instalado está congelado em `backend/requirements-test-lock.txt`; `pip check` não encontrou inconsistências.

A biblioteca Starlette emitiu aviso de depreciação do adaptador httpx no TestClient; os testes passaram. Isso não alterou o caminho de produção. No ambiente global anterior houve avisos de encerramento do pyreadline3 após testes aprovados; eles não ocorreram nos testes dos ambientes isolados.

Probabilidades públicas são limitadas a [0,1] e acumuladas monotônicas. Termos de compromisso não recebem curvas, falta de suporte retorna `null`, filtros/paginação mantêm o município/modalidade e consultas inválidas retornam 422. Ausência de artefato novo não impede o histórico antigo.

## Compatibilidade das rotas existentes

Comparação com `backend/app/main.py` do commit anterior `f3df4cc`, sob os mesmos dados, tanto no ambiente anterior quanto no ambiente isolado novo: 13 consultas HTTP 200 com JSON idêntico. Recortes: health, catálogo, fiscal estadual/João Pessoa, administrativo estadual/João Pessoa, modelo estadual/João Pessoa/validação/convênio/busca/página 2 e transições de João Pessoa.

O teste não certifica todas as combinações de filtros nem disponibilidade de APIs externas. As rotas existentes de Siconfi e a exportação de dossiê não tiveram alteração de lógica.

## Frontend e navegação

`npm run typecheck` e `npm run build` aprovados. Build final usa o endereço padrão da API local, porta 8000; a prévia de homologação usou build com `RADAR_API_URL=http://127.0.0.1:8001`. `next-env.d.ts` regenerado pelo Next foi restaurado ao conteúdo original. Não houve alteração do CSS global.

Navegador: `/modelo` abriu; João Pessoa selecionada; contrato de repasse e convênio mostraram curvas diferentes; termos de compromisso exibiram ausência de validação e nenhuma probabilidade; pendentes mostraram previsões condicionais ou ausência de suporte. O aviso de calibração e a explicação da subamostra do MAE foram conferidos. A apresentação visual da nova seção foi inspecionada, sem problemas evidentes de legibilidade no tamanho testado. Não houve auditoria de todos os breakpoints.

Panorama fiscal e histórico administrativo continuaram carregando pela navegação. O histórico 5X permaneceu disponível na mesma aba do modelo, separado do financeiro. Projeções orçamentárias anteriores ficaram em seção recolhível dentro da própria aba, sem alterar a aba de orçamento.

## Entrega e limites

As mudanças em arquivos compartilhados de frontend restringem-se às entradas `modelo` de título/subtítulo/fontes; não mudam as outras páginas. Os servidores de homologação iniciados nesta revisão foram encerrados. Nenhum servidor original nas portas habituais foi encerrado.

Não houve deploy no Render, commit, push, merge, troca de branch ou criação de tag. Os documentos finais acadêmicos e evidências humanas continuam sendo responsabilidade da equipe. A implementação é reproduzível e utilizável para pesquisa exploratória, mas o desvio de calibração e a falta de avaliação prospectiva impedem considerá-la uma previsão individual pronta para operação empresarial.
