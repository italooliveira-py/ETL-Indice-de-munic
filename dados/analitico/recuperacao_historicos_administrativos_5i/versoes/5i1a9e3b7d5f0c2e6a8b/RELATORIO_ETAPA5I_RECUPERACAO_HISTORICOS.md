# Relatorio Etapa 5I - Recuperacao dirigida e validacao de historicos

## Resumo

A descoberta identificou um OpenAPI oficial novo do modulo Gestao de Parcerias com rotas de proposta, parceria, historico de parceria, historico de proposta, ordem de pagamento e cronograma de desembolso. O OpenAPI foi recuperado e validado como JSON. A POC foi limitada a 20 instrumentos da Paraiba: cinco ancoras E06 e quinze IDs da coorte 2024.

A rota legada de historico de situacao e o arquivo legado de desembolsos retornaram HTTP 404. A rota atual de propostas discricionarias retornou 15/15 registros atuais para os IDs de 2024. A rota nova de propostas retornou HTTP 200, mas zero registros para os mesmos 15 IDs, indicando falta de vinculacao entre o identificador historico e o modulo novo, nao ausencia do instrumento.

## Reconciliacao financeira

Os 202 eventos positivos pertencem a 154 instrumentos; 30 tiveram primeiro evento dentro de 365 dias e 124 tiveram primeiro evento depois de 365 dias. Portanto, L0=30 porque L0 e uma classe dentro da janela; os outros 124 sao L1 condicional. Os 88 instrumentos restantes nao possuem evento positivo no arquivo local e permanecem C2/L2. A soma de eventos nao e uma soma de instrumentos: ha multiplos eventos por instrumento.

## Historico administrativo

Foram preservados 15 campos candidatos de evento de celebracao em respostas atuais da API discricionaria. Eles possuem data candidata, mas nao fornecem sequencia historica, data de registro, data de disponibilidade nem prova PIT. Assim, nao foram promovidos a historico administrativo reconstruido.

## Classificacao financeira C0-C4

- C0: 154 instrumentos com evento positivo observado.
- C1: 0 sem evento com acompanhamento documental verificavel.
- C2: 87 sem evento e acompanhamento incompleto.
- C3: 0 inconsistentes.
- C4: 1 com flag concorrente de anulacao/rescisao no snapshot, sem data do evento.

Nenhum caso foi convertido em censura valida C1.

## Avaliacao

Qualidade do event log: **EL-B - reconstrucao parcial**. A transicao assinatura -> primeiro evento financeiro pode ser observada, mas o fluxo administrativo completo nao. Acompanhamento financeiro: **AF-C - apenas eventos positivos observados**.

Alvos: A=V2, B=V2, C=V3, D=V3, E=V3. A etapa 5I nao autoriza modelagem.

## Trilha 5J

A trilha recomendada e **J-C - recuperacao complementar**. A proxima etapa deve obter o vinculo concreto entre IDs locais e `id_parceria`/`id_historico_*`, alem de timestamps de disponibilidade. Nao executar 5J automaticamente.

## Integridade

E06, 5F.1 e 5H foram somente lidos. Nao houve treinamento, metricas preditivas, instalacao, coleta massiva ou Git.
