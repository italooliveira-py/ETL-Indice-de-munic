# Relatório Etapa 5F — Viabilidade de validação temporal independente

## 1. Escopo

Auditoria somente-leitura realizada em 2026-11-27T09:41:50.657384-03:00. Foram consultados E06 `4h1a7c9e3b5d0f2e6a8c`, 5C `5c1a9e3b7d5f0c2e6a8b`, 5D, 5D.1, 5E `5e1b9e3b7d5f0c2e6a8b` e 5E.1 `5e1a9e3b7d5f0c2e6a8b`. A versão intermediária inválida da 5E não foi usada.

Não houve treinamento, cálculo de métricas preditivas, coleta externa, instalação de dependências, operação Git ou alteração de versões anteriores.

## 2. Nova coorte local

O maior snapshot local do Transferegov contém 24.662 linhas e 242 instrumentos assinados em 2024. Não foram encontrados instrumentos assinados em 2025 ou 2026. Os 242 IDs estão no `censored.parquet` do E06, mas não pertencem ao benchmark maduro.

Todos os 242 IDs são únicos, representam 122 municípios e têm as modalidades `CONTRATO DE REPASSE` (98), `CONVENIO` (30) e `TERMO DE COMPROMISSO` (114). Esta última é uma modalidade nova em relação ao benchmark maduro.

## 3. Maturidade e censura

Na data da auditoria (2026-11-27), os 242 instrumentos atingiram maturidade lógica de 365 dias. Porém, o snapshot documental está limitado a 2024-12-31; a janela de 365 dias não estava completa no corte original para nenhum deles. Apenas um instrumento tem primeira data de desembolso observada localmente dentro da janela. Os campos de desfecho permanecem nulos nos 242 registros.

Classificação da auditoria: A observável/documentada = 1; B madura logicamente mas documentalmente incompleta = 241; C janela ainda não concluída na data atual = 0; D inconsistente = 0.

Há valor financeiro não nulo em 154 instrumentos, mas isso não prova sozinho que o primeiro desembolso ocorreu dentro dos 365 dias. A primeira data de desembolso observada existe em 1 caso. A fonte está desatualizada em aproximadamente 696 dias na data da auditoria.

## 4. Independência dos IDs

Não houve sobreposição de IDs entre a nova coorte e os 5.359 instrumentos maduros E06, M0 da 5C, previsões da 5E ou matrizes S1/S2/S3. A coincidência de municípios não é sobreposição de instrumentos: os 122 municípios da coorte também aparecem no benchmark histórico.

## 5. Cobertura de preditores

Os sete preditores-base E06 estão presentes para os 242 instrumentos no snapshot local e marcados como congelados na origem. Isso não resolve a observabilidade do alvo. A categoria `TERMO DE COMPROMISSO` exige revisão de esquema antes de qualquer aplicação futura.

TSE: cobertura local direta para a nova coorte = 0; os arquivos 5A contêm somente os IDs maduros históricos e não documentam resultados eleitorais municipais de 2024 para esses instrumentos. CAPAG: classificação presente nos 242, mas 0 elegíveis point-in-time; 160 têm categorias A+/A/B/C e 82 são `n.e.` ou `n.d.`. SICONFI: cobertura de instrumentos = 0 nas matrizes S1/S2/S3; continua não-PIT.

## 6. Modelos e protocolo

A 5E preservou candidatos B0, B1, regressão logística e Random Forest, com seeds 42 e 2025, transformações ajustadas no treino e configurações registradas. Não existe modelo único aprovado para produção. O plano 5G mantém o conjunto fixo de candidatos e exige congelamento antes da leitura dos rótulos atualizados.

## 7. Decisão

**VIABILIDADE DA VALIDAÇÃO INDEPENDENTE: VIÁVEL CONDICIONADA.**

A coorte é nova e independente por instrumento, e os preditores-base podem ser reconstruídos. Entretanto, não há rótulos documentados suficientes no snapshot local, a fonte está congelada em 2024-12-31, TSE não cobre a coorte, CAPAG não é PIT elegível e SICONFI não possui cobertura de IDs. A próxima fase deve atualizar e datar as fontes antes de qualquer avaliação; esta etapa não autoriza treinamento nem métricas.

## 8. Próxima ação

Atualizar documentalmente os 242 instrumentos, reconciliar os eventos financeiros e suas datas de disponibilidade, revisar a nova modalidade e decidir previamente quais blocos de preditores permanecerão no protocolo. Somente após esses gates deve ser considerada uma futura validação temporal independente.
