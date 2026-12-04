# Etapa 5AA — Design do MVP preditivo experimental

## Intenção

Transformar o motor 5Y auditado em uma camada de inferência experimental
executável, reproduzível e consumível pelo backend, sem alterar a 5Y, a 5Z,
os 19 Parquets ou os modelos serializados originais. A entrega deve permitir
inferência individual, lote, replay temporal, reprodução das 1.542 predições
5X, métricas e dossiê com a natureza de cada resultado explicitada.

## Decisões e restrições

- O alvo permanece `dias entre assinatura e primeira EM_EXECUCAO observada`,
  condicionado a instrumento elegível com transição observada.
- O candidato inicial é `M2_RandomForest_log1p_sem_ibge`, selecionado na 5Y
  apenas experimentalmente; M1 permanece carregável e comparável.
- A reprodução das predições 5X será feita com M1, pois o valor persistido
  corresponde ao modelo com `codigo_ibge`; ela ficará separada do candidato M2.
- O carregamento de `.joblib` ocorrerá somente após manifesto, hash, origem e
  ambiente serem verificados. Nenhum modelo será alterado.
- O serviço rejeita modalidade não modelada, categoria desconhecida, campos
  ausentes ou posteriores à assinatura. Lotes continuam após falhas individuais.
- Cenários otimista/neutro/pessimista permanecerão nulos com
  `status_calibracao=NAO_VALIDADO`; não será usado `previsão ± MAE`.
- Replay temporal de validação/teste é demonstração histórica, não validação
  prospectiva independente. O teste 2022–2023 continua descritivo/reutilizado.
- A 5Z `5z_20261204_r2` permanece imutável e será referenciada por versão/hash.

## Abordagens consideradas

### 1. Expor diretamente o motor 5Y

Seria rápido, mas acoplaria o backend aos detalhes do script científico e não
separaria claramente reprodução, replay e inferência nova.

### 2. Serviço 5AA independente sobre artefatos autenticados — escolhido

Um módulo novo valida payloads, carrega modelos autenticados, executa M1/M2,
produz respostas estáveis, processa lotes e integra consultas 5Z. Scripts de
resultados geram reprodução, replay, auditoria PIT e métricas em arquivos
versionados. É a opção que entrega funcionalidade efetiva preservando os
artefatos anteriores.

### 3. Somente replay pré-calculado

Seria o caminho mais conservador, mas não atenderia à inferência experimental
individual/lote exigida. Será mantido como fallback da demonstração pública.

## Arquitetura

### Motor e serviço

`scripts/servico_inferencia_inteligencia_administrativa_5aa.py` será o ponto de
entrada read-only. Ele expõe `listar_modelos_disponiveis`,
`validar_entrada_preditiva`, `prever_instrumento`, `prever_lote`,
`consultar_metricas_modelo`, `consultar_predicao_historica`,
`consultar_cobertura_preditiva` e `gerar_dossie_com_previsao`.

O loader recebe um diretório 5Y local ou um pacote restrito 5AA, valida os
hashes declarados no manifesto, compara as versões de Python/numpy/pandas/
scikit-learn/joblib e somente então chama `joblib.load`.

### Evidências

`scripts/gerar_resultados_5aa.py` produzirá reprodução 5X com M1, replay com
M2 sobre validação/teste, métricas com denominadores, auditoria PIT, análise de
resíduos, auditoria de censura descritiva e exemplos de demonstração. Não será
criado novo treinamento sem uma lacuna comprovada; o trabalho usa os modelos
5Y já produzidos.

### Distribuição

Será gerado um pacote complementar versionado. A edição backend restrita conterá
os dois `.joblib` autenticados; a edição demonstração/pública conterá código,
resultados e replay pré-processado, mas nenhum modelo serializado. Ambas
referenciarão 5Z por versão e hash, sem duplicar os 19 Parquets.

## Fora de escopo

- Validação prospectiva real.
- Promessa de data de execução.
- Predição universal para instrumentos censurados sem transição observada.
- Cenários calibrados sem amostra de calibração independente.
- Dados fiscais, classificação GOV/IFES, novos downloads ou instalação de
  dependências.
- Alterações na 5P–5Z e nos `.joblib` originais.

## Critério de sucesso

O pacote restrito será classificado `MVP_EXPERIMENTAL_FUNCIONAL` somente se o
loader autenticado, reprodução, inferência individual/lote, replay, integração
5Z e testes passarem. A documentação continuará classificando a validade
prospectiva como indisponível e os cenários como não calibrados.

## Decisões de implementação

- A interface primária será uma biblioteca/CLI Python com payloads JSON; um
  adaptador HTTP fica opcional e não introduz framework novo.
- O ambiente suportado é o ambiente registrado no manifesto 5Y, com falha
  fechada para qualquer divergência de Python, numpy, pandas, scikit-learn ou
  joblib.
- O pacote restrito será um diretório/ZIP local autenticado por SHA-256 e
  acompanhado de instruções de acesso; não será criada criptografia ou gestão
  de segredos não existente no repositório.
- Reprodução será avaliada por linha com tolerância absoluta de `1e-9` dias e
  também por reconciliação de métricas; replay usará as matrizes congeladas 5P,
  mantendo validação/teste e seus papéis científicos.
- Os identificadores históricos da demonstração seguem o escopo já aprovado
  na 5Z; não há nova publicação de dados além do material administrativo
  existente.
- O contrato 5AA define falha parcial de lote por item, com `status=INVALIDO`
  e `codigo_erro`, sem abortar itens válidos.
