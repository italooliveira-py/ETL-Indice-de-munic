# Checkpoint de Continuidade — Etapa 4P

## Estado

- Namespace: `dados/analitico/ampliacao_historica_siconfi/versoes/4p1a7c9e3b5d0f2e6a8c/`
- Lote concluído: 204 municípios S1 × exercícios 2017–2018.
- Consultas: 408; HTTP 200: 408; itens brutos: 280.991.
- Observações normalizadas: 407; uma resposta sem itens foi preservada como ausência.
- Matrizes: `matriz_experimental_S1.parquet`, `matriz_experimental_S2.parquet`, `matriz_experimental_S3.parquet`.
- Treinamento: não executado.
- E06 e namespaces anteriores: preservados.
- Git: nenhuma operação executada.

## Gates de verificação

- Cache e hashes: aprovados pelo manifesto e `checksums.sha256`.
- Identificação municipal/exercício: aprovada; chaves município-ano sem duplicidade após normalização.
- Rubricas: aprovadas com separação de restos processados/não processados e sem soma de contas-filhas.
- Nulos: preservados; ausência não convertida em zero.
- Seleção as-of: aprovada por função dedicada; não seleciona observação posterior à assinatura sob S1/S2/S3.
- Cardinalidade: cada matriz conserva os 5.359 IDs do E06 sem multiplicação.
- Alvo, partições e censura: preservados por junção `one_to_one`; nenhum desfecho foi recalculado.
- `pytest`: não executado; pacote ausente no Python 3.12 x64. Verificações manuais equivalentes passaram.

## Limitações

Os 120/123/150 dias são proxies do contrato anterior, não comprovação de publicação pública. A API DCA não fornece histórico de revisão nesta resposta. Portanto, a cobertura é suporte experimental e não autorização para treinamento ou para tratar os valores como PIT comprovado.

## Continuidade

Revisar este checkpoint e autorizar separadamente a expansão 2015–2016, caso a equipe aceite a comparabilidade condicionada. Não alterar o E06, não substituir os nulos e não usar dados CAPAG posteriores como preditores históricos.
