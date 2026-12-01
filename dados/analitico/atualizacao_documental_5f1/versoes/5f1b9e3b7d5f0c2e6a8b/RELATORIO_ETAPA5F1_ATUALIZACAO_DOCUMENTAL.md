# Relatório Etapa 5F.1 — Atualização documental e reconciliação financeira

## Resumo

Pacote 5F utilizado: `5f1a9e3b7d5f0c2e6a8b`. Esta etapa preservou o E06 e trabalhou exclusivamente com os 242 IDs de 2024. Foram feitas consultas oficiais dirigidas de prova de conceito e usada a versão local existente do artefato financeiro Transferegov temporal `95534890b62018db9922`.

Não houve treinamento, previsão, métrica preditiva, expansão territorial, instalação ou Git. Nenhum rótulo foi escrito no E06.

## Fontes e atualidade

Nota de transporte: a verificacao direta preservou respostas HTTP 200 para o OpenAPI e para as propostas que possuem JSON bruto; o log automatizado tambem registra falhas transitorias HTTP 502 em tentativas distintas. As falhas foram mantidas no log e nao foram tratadas como ausencia da fonte.

A API oficial OpenAPI respondeu HTTP 200 e foi preservada, mas seus 13 caminhos documentados não incluem execução financeira/desembolsos. O endpoint oficial de atualização respondeu `2026-11-23T06:35:59`. A página oficial de downloads aponta para o recurso histórico de desembolsos, mas o recurso retornou HTTP 404 nesta execução. A prova de conceito consultou cinco propostas, apenas para identificação; não foi tratada como evidência financeira.

O artefato local `eventos_financeiros.parquet` possui 9411 eventos, chave `id_desembolso` única, data máxima 2026-07-10, e contém 202 eventos associados aos 242 IDs. Seu manifesto local registra artefato completo, consulta confirmada, cobertura de modalidade e regra de positividade `valor > 0`. O schema não possui campos explícitos de cancelamento/estorno/tipo de evento, limitação mantida.

## Reconciliação

- Eventos financeiros associados à coorte: 202.
- Eventos positivos: 202.
- Eventos positivos dentro de 365 dias: 40; correspondem a 30 instrumentos L0.
- Eventos positivos após 365 dias: 162; correspondem a 127 instrumentos.
- Duplicidades por `id_desembolso`: 0 detectadas.
- Cancelamentos/estornos: não classificáveis pelo schema; não foram convertidos em zero nem descartados.

Classificação documental: L0=30, L1=124, L2=88, L3=0, L4=0. L0 é candidato a Y=0. L1 é candidato condicional a Y=1 porque o primeiro evento positivo localizado ocorre após a janela. L2 permanece pendente: ausência de linha não foi convertida automaticamente em Y=1.

## Termo de Compromisso

Os 114 instrumentos `TERMO DE COMPROMISSO` foram preservados como subcoorte TC-D. A documentação local não foi suficiente para demonstrar equivalência de regime, fluxo financeiro e semântica de desembolso com `CONVENIO` ou `CONTRATO DE REPASSE`. Eles não foram fundidos nem excluídos silenciosamente.

## Preditores e fontes complementares

Os sete preditores-base E06 permanecem disponíveis para os 242 e congelados na origem. A coleta financeira serviu somente à qualificação de Y. TSE continua sem cobertura direta para a coorte de 2024. CAPAG possui classificação local para 242, mas nenhuma é elegível PIT. SICONFI permanece não-PIT e não foi reaberto.

## Parecer 5G

**VIABILIDADE 5G: G-B — pronta somente para avaliação limitada.**

Há 154 candidatos L0/L1, dos quais 67 pertencem às modalidades conhecidas pelo E06. Há 88 pendentes e 114 TC-D. Uma futura avaliação, se autorizada, deverá ser limitada a protocolo previamente congelado, sem selecionar modelos pelos rótulos novos, sem alegações TSE/CAPAG/SICONFI e sem incorporar TC-D sem resolução documental.

## Próxima ação

Manter L2 pendente, obter documentação financeira oficial atualizada ou um recurso oficial equivalente, resolver TC-D e somente então submeter um protocolo 5G limitado à aprovação humana. Esta etapa não libera a Etapa 5G automaticamente.
