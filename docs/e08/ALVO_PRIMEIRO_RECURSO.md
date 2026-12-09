# Escolha do alvo: quando chega o primeiro recurso

Implementação posterior desta proposta: [primeiro recurso v1](../primeiro_recurso/README.md). As observações abaixo registram a etapa de análise anterior ao novo treinamento.

Análise de 09/12/2026, após o usuário confirmar que o evento de interesse é o primeiro recebimento. Esta análise complementa o parecer anterior; não altera o modelo publicado nem as abas da aplicação.

## Recomendação

Adotar como evento financeiro inicial **o primeiro desembolso federal positivo válido registrado por instrumento**. Para o primeiro MVP, medir o prazo a partir da assinatura e estimar a distribuição do tempo até esse evento, incluindo instrumentos ainda sem evento. Exibir probabilidades em 6, 12, 18 e 24 meses; apresentar prazo mediano somente quando a probabilidade acumulada atingir 50% dentro do horizonte com suporte nos dados.

Essa é a alternativa atualmente mais viável e auditável, mas apoia principalmente planejamento de instrumentos assinados. Para a decisão comercial **antes de captar**, o alvo final deve começar na data da análise da oportunidade ou da proposta e incluir propostas não celebradas. Um modelo treinado só em instrumentos assinados não estima a chance de uma oportunidade ainda não contratada gerar recurso.

## Comparação das opções

| Alvo | Aderência à pergunta | Observabilidade | Decisão |
|---|---|---|---|
| Assinatura → primeiro EM_EXECUCAO | Baixa: registro administrativo não comprova recebimento | Histórico incompleto para quem não tem evento, conforme parecer 5O | Manter como histórico administrativo; não usar como alvo de recebimento |
| Assinatura → primeiro desembolso positivo | Alta para chegada do repasse após contratação | Datas/valores de desembolso e vínculo com instrumento são publicados; validar cobertura, reversões e semântica | **Alvo principal do MVP financeiro** |
| Proposta → primeiro desembolso positivo | Alta para prospecção anterior à assinatura | Exige população completa de propostas, inclusive não celebradas; vincular proposta/instrumento e estados com datas | Próxima etapa após auditar vínculos e população |
| Data da decisão comercial → primeiro recurso | Maior aderência à rotina da Inovvatis | Depende de histórico interno datado das oportunidades e decisões | Objetivo empresarial posterior, com CRM ou coorte prospectiva |
| Assinatura → primeiro desbloqueio/liberação para uso | Alta quando interessa iniciar execução com o recurso | Exige validar datas e cobertura do arquivo de desbloqueio, separadamente por modalidade | Alvo complementar relevante, especialmente em contratos de repasse |
| Recebeu até 365 dias: sim/não | Útil para uma janela fixa, mas perde informação sobre quando | Negativo exige 365 dias de acompanhamento financeiro comprovado | Saída de probabilidade derivada da curva; não escolher 365 apenas por conveniência |
| Assinatura → primeiro pagamento ao fornecedor | Mede saída financeira/execução, posterior à chegada do repasse | Outra tabela e outra semântica | Não corresponde à pergunta atual |

**Chegada e disponibilidade para uso precisam de rótulos separados.** Desembolso/ordem bancária registrada não é, automaticamente, prova de saldo desbloqueado ou de crédito bancário efetivamente disponível. O Transferegov distingue liberação e desbloqueio em sua [orientação oficial](https://www.gov.br/transferegov/pt-br/comunicados/comunicados-gerais/2019/comunicado-no-26-2019-2013-liquidacao-de-despesas-relacionadas-a-transferencias-voluntarias). Não aplicar uma regra jurídica única a instrumentos de modalidades, valores e safras diferentes.

## Contrato recomendado do alvo

- Unidade: instrumento municipal da PB, com ID único; modalidades identificadas separadamente.
- Origem: data da assinatura, para o modelo inicial; somente informações disponíveis nessa data nas entradas.
- Evento: primeira data válida de desembolso federal positivo, vinculado ao instrumento, não duplicado, sem reversão conhecida que invalide o recebimento. Não misturar ingresso de contrapartida municipal, empenho ou cronograma previsto.
- Data observada: a data registrada na tabela de desembolsos. Confirmar no dicionário e por amostragem sua relação com emissão de OB/crédito bancário. Até essa validação, denominar a saída “primeiro desembolso registrado”, não “dinheiro disponível na conta”.
- Valor mínimo: inicialmente positivo, em centavos. Se houver liberações simbólicas, analisar separadamente tempo até parcela material, com limiar justificado pelo demandante; não escolher limiar para melhorar métricas.
- Anomalias: evento antes da assinatura, depois do corte, data ausente ou ordem inconsistente são auditados/quarentenados. Não converter desembolso anterior à assinatura em zero dias.
- Sem desembolso: manter acompanhamento até uma data comprovada de cobertura da fonte; ausência de registro só se torna informação de censura depois dessa validação.
- Cancelamento/rescisão terminal antes do recebimento: evento concorrente quando a terminalidade e a data forem comprovadas. Reaberturas exigem definição de episódio ou modelo multiestado. Não fingir que cancelados continuam esperando normalmente.
- Término previsto da vigência: não usar automaticamente como fim do acompanhamento. A data pode mudar e não prova interrupção da observação financeira.
- Atualização de instrumento já pendente: estimar probabilidade de receber nos próximos 6/12 meses, condicionada à espera já observada; só utilizar dados de atualização disponíveis na data da consulta.

A literatura mostra que ignorar eventos concorrentes pode distorcer as probabilidades de interesse: [Schuster et al., 2020](https://pubmed.ncbi.nlm.nih.gov/32165133/). A escolha concreta entre riscos concorrentes, sobrevivência simples ou classificação por horizontes depende da auditoria dos estados e datas; não basta selecionar uma biblioteca.

## Evidência empírica disponível

Foi executado `python -m e08_temporal.auditoria_primeiro_recurso`. Entradas: Parquet administrativo do Radar e snapshot financeiro já existente, com data de arquivo 08/12/2026. Resultados em `AUDITORIA_PRIMEIRO_RECURSO.json`, incluindo hashes de entrada:

- 5.601 instrumentos únicos e 223 municípios.
- 9.358 registros financeiros; 4.485 instrumentos com primeiro desembolso positivo identificado.
- 1.116 instrumentos sem correspondência positiva válida. Não foram rotulados como nunca recebidos ou como falhas.
- No recorte disponível: zero registros com data anterior à assinatura, posterior à data do arquivo, valor/data inválidos, chaves duplicadas ou valor não positivo.
- O catálogo de instrumentos termina em **31/12/2024**. O snapshot financeiro recente não acrescenta por si só os instrumentos assinados em 2025–2026. Atualizar o catálogo e seus vínculos é necessário.

Esses controles validam consistência interna do recorte, não completude do universo de transferências nem conciliação bancária. As contagens por safra e horizonte são descritivas; não são probabilidades previstas nem corrigidas para censura. Não calcular “taxa de sucesso” usando apenas quem recebeu, nem contar cada fotografia anual do mesmo instrumento como um caso independente.

## O código de primeiro desembolso anterior é um ponto de partida, com correções necessárias

Em `src/e05_tempo_desembolso/tempo_primeiro_desembolso.py` e módulos relacionados:

1. `preparar` aplica `clip(lower=0)` ao tempo do evento: isso mascara datas anteriores à assinatura. A nova construção deve rejeitá-las ou investigá-las.
2. A existência de data de desembolso define evento sem, nessa função, limitar explicitamente ao corte. Cada coorte de treino precisa ter seus eventos e acompanhamento truncados à origem de treino.
3. O fim de observação usa o mínimo entre vigência atual e carga; a documentação mantém anulados em risco até esse fim. Isso precisa de revisão de cobertura e eventos concorrentes.
4. A divisão por ano da assinatura não impede usar desfechos futuros no treino. Na sobrevivência, reconstruir também a censura administrativa em cada origem; não basta selecionar safras.
5. O trimestre parcialmente observado é expandido como uma linha inteira sem evento; isso precisa ser tratado na discretização, com intervalos completos ou exposição apropriada.
6. O Brier anterior descarta casos censurados antes do horizonte. Isso pode selecionar uma amostra não representativa; avaliar ponderação por censura quando suas hipóteses forem sustentáveis.
7. O marcador “21 trimestres” quando a curva não chega a 50% é um limite além do horizonte, não uma previsão válida de 63 meses.
8. Trimestres de 91 dias não são exatamente três meses de calendário; definir e exibir os horizontes com a mesma convenção.
9. A população mais recente foi usada como porte fixo. A nova versão deve usar a publicação disponível na assinatura.

Não foram alterados esses experimentos antigos nesta análise, para preservar a evidência de como foram executados. A próxima implementação deve criar uma versão financeira própria, com testes dos contratos acima.

## Fontes que podem alimentar a nova versão

Verificação realizada em 09/12/2026; evidência estruturada em `VERIFICACAO_FONTES_PRIMEIRO_RECURSO.json`:

| Fonte | Uso | Disponibilidade efetivamente verificada |
|---|---|---|
| Transferegov, desembolsos oficiais | Evento, data, valor, vínculo por NR_CONVENIO | HEAD HTTP 200 no ZIP oficial, 17.161.769 bytes. Não foi feito novo download integral nesta verificação; o recorte já presente foi auditado |
| Transferegov, API REST discricionárias | Consultas complementares conforme endpoints/contratos disponíveis | A documentação retornou HTTP 503 nesta tentativa; não foi confirmada coleta por endpoint REST |
| Siconfi | Contexto fiscal histórico e demonstrativos | Consulta real RREO de João Pessoa/2025 concluída, com valores de receita e despesas |
| Tesouro/CAPAG, API CKAN | Descoberta de arquivos históricos e suas revisões | HTTP 200, `success=true`, 17 recursos no catálogo. Os dados tabulares são arquivos XLSX; não foi baixado/normalizado o painel histórico completo |
| IBGE/SIDRA | População histórica por município/ano | HTTP 200; João Pessoa/2025, tabela 6579, população estimada 897.633 |

O [catálogo oficial de downloads](https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados) publica propostas, convênios, desembolsos, histórico de situações, pagamentos e desbloqueio de contratos de repasse. A coleta automatizada pode combinar APIs e arquivos oficiais. Nem todas as fontes fornecem uma API REST com os campos completos de interesse.

A API da CAPAG fornece o catálogo de recursos, não uma tabela municipal histórica pronta; datas `created/last_modified` também não provam, sozinhas, disponibilidade histórica do conteúdo atual. O próprio catálogo descreve revisões e alterações de metodologia. O Siconfi consultado hoje pode conter retificações: ano de exercício não garante que aqueles valores eram conhecidos na assinatura. Precisamos reconstruir vintages verificáveis e deixar ausentes os atributos sem comprovação temporal.

## Estratégia de modelo e avaliação

Primeiro congelar catálogo completo de instrumentos/propostas, desembolsos, data de carga, históricos de cancelamento e, se disponível, desbloqueios na mesma geração. Validar cobertura e conciliar valores agregados. Construir uma linha por instrumento antes de expandir intervalos de risco.

Comparar uma curva de referência por modalidade/órgão com logística de risco em tempo discreto e uma versão LightGBM de risco discreto; incluir riscos concorrentes se as datas forem confiáveis. Modelos de regressão de dias apenas entre recebidos podem ser análises secundárias, explicitamente condicionais, mas não devem excluir os pendentes da pergunta principal.

O produto principal será `P(primeiro desembolso registrado até h | informações disponíveis na origem)`, por horizonte, considerando o processo de recebimento e eventos concorrentes. Para pendentes, calcular a probabilidade condicional do próximo intervalo sem pressupor que o recebimento ocorrerá inevitavelmente. Usar os quantis apenas quando identificáveis e apoiados nos dados.

Métricas: Brier por horizonte e calibração como principais para as probabilidades; comparação com referência simples e intervalos por município; utilidade por capacidade/custo com a organização. Para prazo, MAE/mediana do erro em dias em coortes e subconjuntos definidos previamente, com as limitações da seleção e censura documentadas. Medir também estabilidade por modalidade, safra, concedente e porte.

**Não comparar o novo MAE financeiro com 227,9 dias como se medisse melhoria do mesmo alvo.** Será um produto com outro evento. Uma previsão honesta de probabilidade com mediana ainda não atingida pode ser mais útil que uma data pontual aparentemente precisa.

## Sequência para a próxima implementação

1. Atualizar catálogo incluindo 2025–2026 e congelar arquivos financeiros/históricos na mesma geração.
2. Validar primeiro desembolso versus desbloqueio e revisar manualmente amostra de instrumentos de cada modalidade.
3. Conciliar os 1.116 sem correspondência e construir estados de evento/censura/concorrência sem imputar sucesso ou falha.
4. Reconstituir dados de contexto disponíveis em cada origem; começar com modalidade, órgão/programa, calendário, valores originais comprovados e histórico anterior de desembolsos.
5. Fechar protocolo temporal e treinar curvas de referência, logística e LightGBM com o mesmo alvo/população.
6. Homologar curvas e horizontes na aba do modelo, mantendo todas as outras abas e os resultados antigos identificados.

Não houve novo treino financeiro nem alteração da aplicação nesta etapa de análise. A confirmação da disponibilidade das fontes não equivale a concluir a coleta histórica, a auditoria de acompanhamento ou a demonstrar melhora preditiva.
