# Etapa 5Z — Distribuição da Inteligência Administrativa

## Intenção

Entregar um pacote transportável para frontend/backend que combine consultas administrativas 5V, homologação 5W e predicções retrospectivas 5X, mantendo a 5Y experimental explicitamente separada. O pacote deve ser reproduzível, auditável e não modificar os pacotes científicos de origem.

## Objetivos

- Copiar os 14 Parquets 5V e os 5 Parquets 5X para uma versão 5Z imutável.
- Expor consultas somente leitura por município, modalidade, instrumento, histórico, transição, episódio, indicador, referência e predicção retrospectiva.
- Produzir dossiê administrativo serializável, separando histórico, referência, predicção retrospectiva e inferência experimental.
- Gerar contratos, exemplos, manifestos, SHA-256, testes e ZIP validado.
- Registrar a 5Y como tecnicamente implementada, experimental e não operacional; não carregar `.joblib`.

## Não objetivos e antiobjetivos

- Não alterar, reconstruir ou sobrescrever 5V, 5W ou 5X.
- Não treinar, inferir, desserializar modelos ou fabricar cenários.
- Não incluir fiscal, SICONFI, CAPAG, PNCP, TSE, credenciais, caches, ambientes virtuais ou `.joblib` no pacote frontend.
- Não implementar interface visual.
- Não transformar métricas históricas em intervalos probabilísticos individuais.

## Abordagens consideradas

1. **Distribuir somente os Parquets:** simples, mas deixa chaves, estados vazios, dossiê e limitações inconsistentes para cada consumidor.
2. **Criar uma camada local de consumo + empacotador 5Z:** recomendada. Centraliza filtros, serialização, estados de disponibilidade, relacionamentos, dossiê e manifestos, sem introduzir serviço ou dependência nova.
3. **Criar serviço HTTP/backend nesta etapa:** adia a entrega e amplia o escopo para infraestrutura, autenticação e operação, que não estão especificadas.

A abordagem 2 é adotada porque atende o frontend/backend com artefatos transportáveis e permite testar todas as consultas offline sobre os Parquets existentes.

## Desenho

- `scripts/consumir_inteligencia_administrativa_5z.py`: carrega o bundle 5Z e implementa as operações de consulta, normalização JSON, estados `DISPONIVEL`, `RETROSPECTIVO`, `EXPERIMENTAL`, `BLOQUEADO` e `INDISPONIVEL`, além do dossiê.
- `scripts/empacotar_distribuicao_inteligencia_administrativa_5z.py`: cria `dados/distribuicao/inteligencia_administrativa/versoes/5z_20261204/` sem sobrescrever uma versão existente, copia somente os 19 Parquets e arquivos de distribuição, gera manifesto/checksums e ZIP.
- `docs/distribuicao_5z/`: contratos, dicionário, mapa de relacionamentos, limitações, guia, relatório e matriz de prontidão usados no pacote.
- `tests/test_distribuicao_inteligencia_administrativa_5z.py`: testes unitários, integração offline, casos vazios, modalidades, dossiês, integridade e ZIP.

O contrato de inferência 5Y aparece como operação `prever_tempo_administrativo`, mas retorna `BLOQUEADO` com motivo explícito no bundle frontend. Nenhum `.joblib` é copiado ou importado pelo consumidor 5Z.

## Critérios de sucesso

- 19/19 Parquets copiados sem divergência de SHA-256 e com contagens preservadas.
- Chaves e cardinalidades administrativas/preditivas reconciliadas, sem órfãos ou duplicação de instrumentos.
- Consultas e dossiês passam em casos reais dos Parquets e em respostas vazias.
- 5X permanece `PREDICAO_RETROSPECTIVA`; termo de compromisso permanece sem modelo.
- 5Y permanece experimental/bloqueada para inferência frontend.
- Manifesto, checksums, documentação, testes e ZIP são válidos e transportáveis.
