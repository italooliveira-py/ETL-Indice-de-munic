# Manifesto preliminar de artefatos

## Auditoria física

| Classe | Quantidade | Tamanho aproximado | Observação |
|---|---:|---:|---|
| Arquivos rastreados no HEAD | 182 | — | Inclui E06 publicado |
| Arquivos não rastreados | 2.317 | 0,94 GiB | Produção acumulada das etapas; não fazer staging global |
| Arquivos ignorados | 139 | — | Inclui caches e artefatos locais |
| Código, testes, configuração e documentação não rastreados | 163 no inventário seletivo | 1,30 MiB | Grupo A candidato, sem `docs/superpowers/**` |
| Pacotes 5P–5T e metadados analíticos selecionados | 463 | 31,61 MiB | Grupo B candidato, sujeito a G4/G5 |
| Candidato total antes da revisão de caminhos | 626 | 32,91 MiB | Nenhum arquivo acima de 50 MiB; quatro arquivos ainda contêm caminhos absolutos |

Os números de grupos são uma fotografia da auditoria. A fotografia atualizada está em `manifesto_artefatos_auditoria_atualizado.csv`; a lista explícita do staging está em `manifesto_staging_final.csv` e exclui o próprio arquivo do cálculo de hash. As três especificações foram normalizadas; o manifesto científico 5F original permanece fora do staging e é substituído pela cópia relativa documentada.

A classificação efetiva dos 463 artefatos analíticos está em `classificacao_artefatos_analiticos.csv`. O exame encontrou 440 publicáveis necessários, 2 publicáveis dispensáveis, 20 modelos `.joblib` condicionados a revisão de serialização e 1 manifesto substituído por cópia relativa.

Os hashes e metadados dos modelos 5Q estão em `auditoria_joblib_5q.csv`. Nenhum modelo foi desserializado.

## Staging preparado

A seleção final do commit contém 612 arquivos candidatos e aproximadamente 16,03 MB, além do próprio manifesto final: 163 itens de código/documentação/testes e 442 derivados analíticos sem `.joblib`. Os 20 `.joblib` permanecem no disco, fora do staging e deste commit, aguardando revisão posterior. O manifesto 5F com caminho absoluto foi excluído; sua cópia relativa está incluída na continuidade. Nenhum dado bruto grande entra no staging.

## Grupo A — publicação prioritária

Propor para staging seletivo:

- `scripts/**`
- `src/**`, excluindo `__pycache__/**` e arquivos ignorados
- `tests/**`, excluindo `__pycache__/**`
- `config/**`
- `docs/**` de documentação de projeto, etapas e continuidade
- relatórios e checkpoints na raiz
- requisitos e README já rastreados ou explicitamente confirmados

Excluir da seleção inicial `docs/superpowers/**` que contenha referências locais a anexos da máquina original, até normalização.

## Grupo B — derivados pequenos candidatos

Avaliar individualmente:

- `dados/analitico/experimento_velocidade_transicao_5p/versoes/5p1a9e3b7d5f0c2e6a8b/**`
- `dados/analitico/diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b/**`
- `dados/analitico/auditoria_tipologias_municipios_5r/versoes/5r1a9e3b7d5f0c2e6a8b/**`
- `dados/analitico/catalogo_estados_transicoes_5s/versoes/5s1a9e3b7d5f0c2e6a8b/**`
- `dados/analitico/auditoria_viabilidade_teae_5t/versoes/5t1a9e3b7d5f0c2e6a8b/**`
- relatórios, README, manifestos, checksums, dicionários, contratos e tabelas pequenas dos demais namespaces.

Modelos `.joblib`, previsões, Parquets e arquivos com identificadores devem ser confirmados quanto a portabilidade, licença e tamanho antes de entrar na lista final.

## Grupo C — fora do GitHub nesta publicação

O snapshot contém aproximadamente 1 GiB em `dados/`. Exemplos de arquivos grandes identificados:

- ZIP nacional `siconv_historico_situacao.zip`, aproximadamente 99,65 MiB.
- `dados/bruto/emendas_temporais_auditoria/originais/emendas-parlamentares.csv`, aproximadamente 67,13 MiB.
- cinco ZIPs históricos de votação TSE entre aproximadamente 39 e 58 MiB.
- Parquets e demais binários analíticos que somam centenas de MiB.

Esses arquivos devem permanecer em armazenamento externo controlado, Git LFS aprovado ou ser reconstruídos por fontes oficiais, sempre com manifesto, URL, data, versão e SHA-256.

## Grupo D — não publicar

Não publicar credenciais, tokens, ambientes virtuais, caches, `__pycache__`, logs locais, temporários, arquivos ignorados ou caminhos absolutos desnecessários. A busca por padrões de segredo não encontrou credenciais, tokens ou chaves privadas no snapshot textual auditado.
