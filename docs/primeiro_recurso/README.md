# Primeiro recurso — implementação financeira v1

Data: 09/12/2026. Alvo adotado após confirmação do usuário: **quando o instrumento recebe o primeiro desembolso federal positivo registrado**. Implementação em `src/primeiro_recurso/`; integração no Radar exclusivamente em Avaliação do modelo. Os resultados administrativos 5X continuam separados e suas rotas/dados não foram substituídos.

## Resultado e finalidade

Foi coletada uma geração oficial nova, construída uma base conciliada e treinados três candidatos em validação temporal. Venceu a curva de referência por modalidade. Logística e LightGBM não demonstraram ganho. O produto entrega curvas exploratórias em 6/12/18/24 meses, mediana quando identificada em até 36 meses, comparação associativa por modalidade e probabilidade condicional para instrumentos ainda aguardando.

O MAE descritivo do prazo é **185,2 dias em 249 casos**, entre 344 recebimentos observados no teste, nos quais os dois modelos têm mediana identificável. É igual ao da referência escolhida. **Não mede os pendentes, não cobre toda a população e não pode ser apresentado como redução dos 227,9 dias do alvo administrativo.** A métrica principal da nova pergunta é o erro das probabilidades por horizonte (Brier), acompanhado da calibração.

O modelo não diferencia de modo validado municípios da mesma modalidade. Não prevê aprovação de propostas não celebradas e não autoriza decidir captar/recusar um projeto automaticamente. O artefato registra `operational_approval=false` e a interface apresenta a limitação de calibração.

## Dados coletados e conciliação

Fontes: arquivos oficiais `data_carga_siconv`, `siconv_proposta`, `siconv_convenio`, `siconv_desembolso`, `siconv_historico_situacao`, obtidos por HTTPS em [Downloads Transferegov](https://api-publica.transferegov.gestao.gov.br/downloads). As cinco datas dos membros ZIP são 09/12/2026; carga publicada 09/12/2026 06:31:17. O corte analítico conservador é o último dia completo, **08/12/2026**.

| Item | Quantidade |
|---|---:|
| Propostas municipais PB coletadas | 54.835 |
| Instrumentos municipais assinados | 6.306 |
| Registros de desembolso vinculados | 9.694 |
| Registros de histórico no recorte de propostas | 303.226 |
| Instrumentos aceitos na conciliação | 6.286 |
| População nas modalidades modeladas | 6.050 |
| Com primeiro desembolso positivo válido | 4.689 |
| Sem pagamento e com terminalidade identificada | 869 |
| Sem pagamento nem terminalidade identificada | 728 |
| Excluídos: terminal sem data / ambíguo / pagamento após terminal | 11 / 6 / 3 |

As assinaturas chegam a 03/12/2026; foram incorporados 415 instrumentos de 2025 e 290 de 2026 ao catálogo antigo. Os 236 termos de compromisso aceitos permanecem na auditoria, mas não recebem previsões: faltam safras de validação comparáveis.

A conciliação compara transações com `VL_DESEMBOLSADO_CONV`, quando informado, com tolerância de um centavo. Não há divergência numérica no recorte aceito. Agregado vazio e ausência de transações na **tabela nacional integral lida até EOF** são registrados como ausência de desembolso **registrado nessa carga**, sem converter o agregado em valor contábil zero. Essa condição ocorre em 1.597 instrumentos aceitos. É uma hipótese de cobertura do registro oficial, não uma prova bancária de ausência de crédito. O código de preparação exige declaração explícita de carga integral para aceitar ausências como acompanhamento; uma tabela parcial não atende ao contrato.

Datas inválidas, duplicações, eventos antes da assinatura, posteriores ao corte ou incompatíveis com a terminalidade são separados. A ordem entre eventos financeiros e terminais no mesmo dia não é inventada. Reabertura ou estado atual incompatível com terminalidade anterior causa exclusão conservadora quando antecede o primeiro pagamento. A vigência prevista não encerra artificialmente a observação.

Os ZIPs nacionais (~347 MB) ficam em `data/cache`, ignorado pelo Git e fora do pacote acadêmico. O recorte preservado em `dados/bruto/primeiro_recurso/20261209` tem aproximadamente 7 MB, com hashes e contagens. Propostas não preservam endereços, contas bancárias, agência, CEP ou identificação do proponente; retêm apenas os campos necessários à identificação municipal e auditoria do projeto.

## Modelo e protocolo

Estados mensais: `0=continua aguardando`, `1=primeiro desembolso`, `2=encerramento terminal antes do desembolso`. Intervalos de meses de calendário até 36 meses. São incluídos apenas intervalos totalmente observados em cada origem, tanto para eventos quanto para não eventos. Um evento em mês ainda incompleto é adiado para a próxima atualização, quando o intervalo estiver completo; não há seleção apenas dos positivos já conhecidos naquele mês.

As probabilidades de pagamento e terminalidade são acumuladas separadamente, consumindo a probabilidade de continuar aguardando. Assim, a curva não pressupõe que todos receberão. Para um pendente sem evento terminal até `a`, a probabilidade de pagar no próximo intervalo é `(F_pagamento(a+h) − F_pagamento(a)) / S_espera(a)`. O denominador exclui os dois tipos de evento. Não se deve usar apenas `1 − F_pagamento(a)`.

Dentro de cada mês, a interpolação para datas não coincidentes com a assinatura usa risco constante. Horizontes que excedem 36 meses desde a assinatura ou modalidades sem validação retornam ausência de estimativa, nunca zero artificial. A mediana só é exibida se a probabilidade acumulada de pagamento alcançar 50% dentro de 36 meses.

Entradas dos candidatos: código municipal, modalidade, ano/mês de assinatura, mês de risco, quantidade de pagamentos anteriores do município e mediana dos prazos anteriores. O histórico usa apenas primeiros pagamentos com data anterior à assinatura do instrumento avaliado, inclusive para reajuste atual. Esses dados reconstroem datas de eventos; não provam quando os registros foram publicados originalmente.

Não entram como preditores: status atual, valores atuais do instrumento, data de pagamento do próprio caso, prorrogações posteriores, CAPAG atual, indicadores fiscais atuais, população atual ou nome atual do ministério sem comprovação histórica. CAPAG/Siconfi/IBGE permanecem fontes de contexto no produto, mas não foram anexados retrospectivamente ao novo treino. Isso evita atribuir ganho a informação que pode ter surgido depois da decisão.

Comparações fixas:

- Referência por modalidade e mês de risco, suavizada com 20 observações equivalentes da curva estadual.
- Logística multinomial L2, `C=0,1`, máximo 1.000 iterações, com imputação/escala ajustadas no treino.
- LightGBM multinomial, 160 árvores, taxa 0,03, 7 folhas, mínimo de 100 observações por folha, L2=10, dois threads e modo determinístico.
- Semente 42. Todos aprendem os mesmos três estados; nenhuma classe recebe peso artificial de balanceamento que altere a prevalência sem correção.

Treinos começam nas assinaturas de 2015. Validações: safras 2021 e 2022; o treino de cada uma termina antes de 01/01 daquele ano, com os eventos e intervalos truncados nessa origem. A seleção minimiza o Brier médio das duas safras e quatro horizontes, sem escolher pelo teste. Teste: safra 2023, treino truncado antes de 01/01/2023. Todos os casos de validação/teste têm 24 meses de acompanhamento na data de carga. Cancelamentos comprovados são eventos concorrentes; o Brier do pagamento considera seu desfecho de pagamento igual a zero, sem tratá-los como desaparecidos do acompanhamento.

São períodos históricos já explorados no projeto. Não há teste prospectivo independente. Os arquivos consultados hoje podem incluir revisões ou lançamentos tardios; datar o evento antes da origem não assegura que o lançamento já estava publicado naquela data. Essa limitação impede alegar backtest estritamente realizado com vintages contemporâneos.

## Resultados

| Candidato | Brier médio de validação, menor é melhor |
|---|---:|
| Referência por modalidade | 0,1421 |
| Logística mensal | 0,1620 |
| LightGBM mensal | 0,1542 |

| Horizonte no teste 2023 | n | Brier | Probabilidade média | Recebimento observado |
|---|---:|---:|---:|---:|
| 6 meses | 386 | 0,0277 | 1,9% | 2,8% |
| 12 meses | 386 | 0,1639 | 12,7% | 19,9% |
| 18 meses | 386 | 0,2606 | 29,4% | 39,6% |
| 24 meses | 386 | 0,2564 | 55,5% | 71,2% |

O modelo selecionado é a própria referência: Brier skill contra ela é zero, assim como o intervalo pareado por bootstrap municipal. Não há ganho incremental para declarar. A subestimação em 24 meses mostra mudança de nível e falta de calibração suficiente para previsão individual. O resultado reforça a prioridade de novos atributos históricos e confirmação prospectiva, sem prometer precisão que não foi observada.

Após fechar a configuração, ela foi reajustada com o recorte observável até 08/12/2026. Há referências para município/modalidade e 483 dos 728 pendentes recebem ao menos um dos horizontes condicionais; os demais não têm suporte de modalidade ou de prazo. O conjunto de códigos e probabilidades completo está no JSON publicado, não em modelo binário de terceiros.

## Reprodução

Ambiente: Python 3.12, dependências diretas em `requirements-e08.txt` e ambiente completo congelado em `requirements-primeiro-recurso-lock.txt`. O treinamento foi reproduzido em ambiente isolado com o lock completo e gerou JSON idêntico byte a byte. Não há novas dependências de ML no servidor Radar.

```powershell
# Na raiz ETL-Indice-de-munic:
python -m venv .validation/primeiro_recurso
.validation/primeiro_recurso/Scripts/python -m pip install -r requirements-primeiro-recurso-lock.txt
$env:PYTHONPATH = 'src'
$env:OMP_NUM_THREADS = '2'
.validation/primeiro_recurso/Scripts/python -m primeiro_recurso.coleta
.validation/primeiro_recurso/Scripts/python -m primeiro_recurso.experimento --publish ../Radar-Municipal/backend/data/modelo/financeiro.json
.validation/primeiro_recurso/Scripts/python -m pytest tests/test_primeiro_recurso.py tests/test_e08_temporal.py -q
```

Sem rede, a transformação/treino usa os Parquets congelados já incluídos; a coleta reaproveita o cache, caso os ZIPs ainda estejam presentes. Para nova carga, informar **novos** diretórios `--cache` e `--output`; a versão anterior deve continuar preservada. O endereço oficial publica a geração atual, portanto um download futuro pode não reproduzir os mesmos bytes. A reprodução exata desta versão é feita pelo recorte congelado e seus hashes. Para a coleta original, os hashes dos ZIPs nacionais estão no manifesto.

O experimento gera `dados/modelagem/primeiro_recurso/v1/base_auditada.parquet`, `validacao.csv` e `financeiro.json`. O JSON registra fontes, hashes de dados e código, ambiente, seed, seleção, métricas por modalidade, exclusões e limites. `--publish` substitui atomicamente apenas `backend/data/modelo/financeiro.json`, localmente. Não faz deploy.

Na raiz Radar:

```powershell
# Ambiente de desenvolvimento do backend com requirements-test.txt:
$env:PYTHONPATH = 'backend'
python -m pytest backend/tests/test_financial.py backend/tests/test_planning.py -q
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

Para congelamento completo do ambiente de testes do Radar, usar `backend/requirements-test-lock.txt`, validado em ambiente isolado com FastAPI 0.165.2, DuckDB 2.0.1 e Uvicorn 0.55.0. O lock de desenvolvimento não altera as dependências de produção existentes.

Endpoint novo: `/api/v1/modelo/financeiro?codigo_ibge=2507507&modalidade=CONVENIO&pagina=1`. O backend apenas lê JSON; não treina nem desserializa joblib. A rota antiga `/api/v1/modelo` permanece intacta, inclusive para o dossiê. `RADAR_API_URL` precisa ser definida antes do build Next para apontar à API de homologação.

## Operação, manutenção e critérios da entrega

Uso permitido nesta versão: investigação exploratória de prazos, comparação entre modalidades e acompanhamento humano de instrumentos assinados. Sem limiar automático de aprovação. CAPAG A+ não altera a previsão financeira sem painel histórico validado e método que sustente o cenário. Probabilidade prevista não mede caixa livre, dinheiro ocioso ou autorização para gasto.

Antes de produção empresarial: validar uma amostra com a organização, conferir o marco bancário/desbloqueio, obter vintages e atributos de projeto disponíveis na decisão, recalibrar em origens apropriadas, medir utilidade/capacidade e confirmar prospectivamente. Responsável nominal e tolerância ao erro precisam ser definidos pela equipe/demandante. Não se cria uma aprovação automática para cumprir uma métrica acadêmica.

A model card desta versão está em `MODEL_CARD.md`. A equipe ainda precisa consolidar relatório/slides, feedback real, contribuições individuais, evidências datadas de extensão e tag `v1.0-final` conforme o PDF da Entrega 8. Não foram inventados registros de reunião, autoria individual ou assinaturas. Uso de IA: Codex apoiou análise, código e documentação do pacote `primeiro_recurso`, da rota `financial.py`, do componente `financial-model.tsx` e dos testes; a equipe deve revisar e ser capaz de explicar o método e as limitações.
