# Model card — primeiro desembolso registrado v1

Data: 09/12/2026. Status: **exploratório, sem aprovação operacional**. Modelo selecionado: curva de referência por modalidade com riscos mensais concorrentes. Não substitui o Random Forest administrativo como se fossem o mesmo alvo.

| Campo | Especificação |
|---|---|
| Finalidade | Planejamento do primeiro desembolso registrado de instrumentos municipais assinados |
| Público | Analistas da Inovvatis com revisão humana |
| Fora de escopo | Aprovar/recusar captação; prever aprovação de propostas não celebradas; inferir caixa livre, crédito bancário ou desbloqueio; atribuir efeito causal à CAPAG |
| Unidade e alvo | Instrumento; assinatura → primeiro desembolso federal positivo registrado, com encerramento terminal como concorrência |
| Dados | Geração oficial Transferegov 09/12/2026, corte 08/12/2026. 6.306 instrumentos; 6.286 conciliados; 6.050 nas duas modalidades modeladas |
| Modalidades | Convênio e contrato de repasse. Termo de compromisso não recebe previsão |
| Cobertura | Tabela nacional integral de transações; totais declarados conciliados quando presentes; ausência na carga não comprova ausência bancária |
| Exclusões | 11 terminais sem data, 6 ambiguidades/reaberturas e 3 recebimentos posteriores ao terminal; demais invariantes no código e manifesto |
| Método final | Riscos por modalidade/mês: contagens de espera, pagamento e terminalidade, suavizadas com 20 observações equivalentes da curva estadual; acumulação de incidências separadas |
| Alternativas | Logística multinomial C=.1, 1.000 iterações; LightGBM 160 árvores, taxa .03, 7 folhas, mínimo 100, L2=10. Seed 42 |
| Preditores candidatos | Município, modalidade, ano/mês de assinatura, mês em risco e histórico de pagamentos municipais anterior à assinatura. A referência selecionada usa modalidade e mês em risco |
| Entradas excluídas | CAPAG/população/fiscal atuais, situação atual como preditor, valores atuais sem prova temporal e dados posteriores do próprio instrumento |
| Horizonte | Curvas até 36 meses; exibição acumulada em 6/12/18/24; condicionais dos próximos 6/12 quando suportadas. Mediana ausente se 50% não for atingido |
| Censura | Intervalos mensais completos até a origem de treino; sem censura automática por fim previsto da vigência. Eventos de intervalos parciais aguardam fechamento mensal |
| Validação | Safras 2021/2022, com cortes em 01/01 de cada ano; seleção pelo Brier médio de quatro horizontes. Assinaturas de treino desde 2015 |
| Teste | Safra 2023, n=386, treino truncado em 01/01/2023. Retrospectivo e reutilizado; todos têm 24 meses de acompanhamento no arquivo final |
| Resultado principal | Validação Brier: referência .1421, logística .1620, LightGBM .1542. Referência selecionada; ganho incremental zero |
| Calibração | Teste 24 meses: média prevista 55,5%, frequência 71,2%. Subestimação material exibida na interface |
| MAE secundário | 185,2 dias em 249 de 344 recebimentos observados, com mediana identificada nos dois modelos. Igual à referência; exclui pendentes e não pode ser comparado a 227,9 dias do alvo administrativo |
| Grupos | Métricas por modalidade no JSON. Sem demonstração de diferenciação municipal; mesmo perfil por modalidade no modelo final |
| Limiar operacional | Nenhum; custos B/C e capacidade de análise não foram definidos pelo demandante |
| Explicação por caso | Modalidade e tempo já aguardado determinam a curva final; comparação associativa. Não mede mérito do município ou efeito de uma intervenção |
| Incerteza | Bootstrap pareado por município para ganho de Brier; zero pois baseline selecionado. Não há intervalo de cobertura calibrada para datas individuais |
| Limitações temporais | Arquivos atuais com datas históricas podem conter lançamentos tardios/retificações. Datas de evento não provam disponibilidade histórica; ano atual extrapola as safras dos testes |
| Manutenção | Nova carga em diretório versionado, reconciliação e reavaliação. Confirmar dados bancários/desbloqueio e obter avaliação prospectiva antes de produção |
| Responsáveis | Equipe técnica e demandante; nomes e responsáveis de manutenção ainda devem ser registrados pela equipe |
| Versão | `primeiro-recurso-v1`; hashes de código/dados/ZIPs no JSON e manifesto. Sem criação de tag ou publicação nesta revisão |

O produto deve continuar exibindo a limitação de calibração, os casos sem previsão e a distinção entre desembolso registrado e dinheiro utilizável. Não usar este modelo para excluir comunidades de oportunidades ou substituir a investigação de um projeto específico.
