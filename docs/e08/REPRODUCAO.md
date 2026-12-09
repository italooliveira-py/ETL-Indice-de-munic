# Reproduzir a revisão E08

Python 3.12. Os comandos abaixo são PowerShell; executar na raiz `ETL-Indice-de-munic`. Os repositórios devem estar lado a lado.

```powershell
python -m venv .venv-e08
.venv-e08/Scripts/python -m pip install -r requirements-e08.txt
$env:PYTHONPATH = 'src'
$env:OMP_NUM_THREADS = '2'
.venv-e08/Scripts/python -m e08_temporal
.venv-e08/Scripts/python -m pytest tests/test_e08_temporal.py -q
```

A fonte padrão é um objeto Git do commit congelado `a18f03ce6c631504ad759f141bf627e9232f7ed3`. Um clone que não contenha a branch precisa obter `feature/transferegov-historico-execucao` do remoto original antes de executar. Nenhum checkout ou merge é necessário. Alternativa para distribuição sem `.git`: extrair o Parquet `subconjunto_elegivel.parquet` do caminho 5P registrado no `benchmark.json` e executar `python -m e08_temporal --matrix caminho/arquivo.parquet`. O SHA-256 deve reconciliar a origem registrada. Não carregar joblib de terceiros.

O módulo escreve `dados/modelagem/e08/{benchmark.json,validation.csv,test_predictions.csv}`. Os resultados incluem ambiente, hashes do código, origem e seed. Para publicar somente esse relatório local na API:

```powershell
New-Item -ItemType Directory -Force ../Radar-Municipal/backend/data/modelo | Out-Null
Copy-Item dados/modelagem/e08/benchmark.json ../Radar-Municipal/backend/data/modelo/benchmark.json
```

## Fotografias fiscais históricas opcionais

`--context historico.csv` aceita `codigo_ibge,available_at,ano_base,capag,endividamento,poupanca,liquidez,populacao`. Cada linha deve representar uma fotografia com data de publicação oficial comprovada, não uma data escolhida para evitar valores ausentes. Consolidar fontes diferentes requer preservar a disponibilidade de cada componente; uma data conjunta só pode ser a mais tardia dos componentes conhecidos. Ausentes continuam ausentes até a imputação dentro do treino; notas faltantes recebem categoria própria.

A junção utiliza publicação anterior ou igual à assinatura, validade de até 730 dias e rejeita duplicatas ou publicação anterior ao fechamento do ano-base. Essa validade é conservadora e deve ser reavaliada por fonte. O módulo não verifica sozinho que uma data declarada no CSV é autêntica: anexar documentos e hashes de origem à auditoria. O snapshot CAPAG atual do Radar não constitui esse painel histórico. Reexecutar com contexto é **outro experimento**, não licença para escolher resultados pelo teste.

## Coleta nova Siconfi e reprodução sem rede

O coletor usa o mesmo adaptador e as mesmas contas do Radar (`backend/app/siconfi.py`). Acesso de saída ao Tesouro é necessário para coleta nova. O recorte padrão é João Pessoa; outros códigos podem ser listados.

```powershell
.venv-e08/Scripts/python -m e08_temporal.coleta --codes 2507507 --publish
```

São guardados os registros oficiais retornados pelo adaptador por exercício em `dados/bruto/e08/2507507/rreo_*.json`, além do manifesto `dados/bruto/e08/2507507.json`. Não são os bytes integrais HTTP: são os registros selecionados pelo adaptador, serializados canonicamente. O manifesto guarda hashes dos registros e do adaptador, data da consulta e hash do histórico normalizado. `--publish` copia a fotografia para `Radar-Municipal/backend/data/modelo/siconfi/2507507.json`. Não faz deploy.

Para reprocessar os registros congelados já incluídos nesta revisão, sem rede:

```powershell
.venv-e08/Scripts/python -m e08_temporal.coleta --codes 2507507 --replay --publish
```

O replay verifica hashes e a reconciliação do agregado. Se o adaptador mudou, interrompe para revisão. Para atualizar dados, executar novamente **sem** `--replay`, revisar diferenças e versionar a nova fotografia. A rota nova prioriza uma fotografia íntegra quando publicada e exibe sua data; não a confunde com consulta atual. Sem fotografia, consulta a API usando cache já existente do adaptador. As abas antigas mantêm seu fluxo anterior.

## Aplicação e testes

Na raiz `Radar-Municipal`, seguir `make setup` e `make dev` do README existente. Nenhuma dependência de ML foi adicionada ao backend de produção. Os experimentos são executados fora do servidor.

```powershell
# Na pasta Radar-Municipal/backend, no ambiente de desenvolvimento com pytest e httpx:
python -m pytest tests/test_planning.py -q
# Na pasta Radar-Municipal/frontend:
npm.cmd run typecheck
npm.cmd run build
```

Rotas novas: `GET /api/v1/modelo/benchmark`; `GET /api/v1/modelo/planejamento?codigo_ibge=2507507&horizonte=3&receita_pct=5&despesa_pct=-5&capag_alvo=A%2B`. A nota `A+` precisa do `+` codificado; o frontend usa `URLSearchParams`.

Conferência manual: abrir `/modelo`, selecionar João Pessoa, aplicar receita +5%, despesa −5%, CAPAG A+. As tabelas devem mudar pelos percentuais; o aviso CAPAG deve dizer que o efeito não é estimável. Conferir o histórico original mais abaixo e visitar `/`, `/orcamento` e `/administrativo`. Em caso de fonte incompleta, não deve aparecer uma previsão preenchida com zeros.

## Publicação e manutenção

Antes do Render, revisar diff, executar testes/build no ambiente fixado, verificar as quatro abas e testar em homologação. `RADAR_API_URL` é usada pelas reescritas do Next **durante o build**; para homologação com outra API, defini-la antes de compilar. Preservar os Parquets antigos e os endpoints existentes. O rollback consiste em voltar o commit da interface/rotas novas, sem alterar os dados 5X.

Atualizar a fotografia após novo fechamento/revisão do Siconfi. Registrar responsável técnico nominal na model card oficial; ainda não informado pela equipe. A projeção permanece exploratória enquanto não existir backtest mais longo com vintages e avaliação independente por horizonte. Não ativar o modelo de prazo para novos instrumentos com esta entrega.
