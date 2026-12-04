# Relatório de publicação — Etapa 5AB

## Estado pré-publicação

O repositório `italooliveira-py/ETL-Indice-de-munic` é público. A branch é `feature/transferegov-historico-execucao`; o HEAD local e remoto antes desta etapa eram `5ae00812144019e5e0b9d869577f330025b7f358`.

O worktree tinha 6.678 arquivos não rastreados, principalmente dados intermediários e demandas fora do escopo. O stage foi planejado por lista explícita, excluindo fiscal/SICONFI/TSE/emendas/TED-MPA, caches, ambientes, modelos e ZIPs.

## Segurança

A varredura dos candidatos não encontrou chaves privadas, tokens GitHub, API keys, senhas, URLs autenticadas ou `.env`. Nenhum segredo é reproduzido neste relatório. O pacote restrito não é elegível para Release pública porque o repositório é público.

## Artefatos

Os três ZIPs foram verificados sem reconstrução: hashes esperados, sidecars, manifestos e checksums internos. Consulte `MAPA_ARTEFATOS_PUBLICADOS.md` para os valores completos.

- 5Z r2: validado, 19 Parquets, zero modelos.
- 5AA demo r7: validado, zero modelos, elegível para destino público.
- 5AA restrito r7: validado, 2 modelos, `PUBLICACAO_RESTRITA_PENDENTE`.

## Resultado

## Registro pos-publicacao

## Evidencias de verificacao

- Suíte selecionada de 5U a 5AA: `111 tests`, `OK`, `4 skipped`, executada no Python 3.12 x64 do ambiente validado.
- `git diff --cached --check`: sem saída antes do commit de publicação.
- Varredura de segredos no stage: `0` achados em `66` arquivos textuais.
- Allowlist do diff: `0` caminhos proibidos; nenhum ZIP, `.joblib`, fiscal, SICONFI, TSE, emendas, TED/MPA, cache ou ambiente.
- Validação dos ZIPs locais: 5Z r2, 5AA demo r7 e 5AA restrito r7 com SHA-256, sidecar e checksums internos consistentes.
- Smoke de portabilidade: import do consumidor 5Z e do motor 5AA concluído com `PYTHONDONTWRITEBYTECODE=1`.
- A restauração em outra máquina exige obter os ZIPs por seus hashes registrados; nenhuma URL de artefato foi inventada.

- Commit publicado: `4cf693064465562b84087a07ef6355539ed1747e`.
- URL do commit: https://github.com/italooliveira-py/ETL-Indice-de-munic/commit/4cf693064465562b84087a07ef6355539ed1747e
- Push normal confirmado em `feature/transferegov-historico-execucao`; o hash local coincide com `git ls-remote`.
- Publicados no GitHub: scripts, testes, contratos, manifestos e documentacao da Inteligencia Administrativa.
- URL remota dos ZIPs 5Z e 5AA demo: ainda nao registrada; nao foi inventado link de download.
- Pacote 5AA restrito: `PUBLICACAO_RESTRITA_PENDENTE`; permanece fora do repositorio publico ate existir destino privado autenticado.
- Classificacao final: `PUBLICACAO_PARCIAL_CONTROLADA`.

Classificação inicial: `PUBLICACAO_PARCIAL_CONTROLADA`. Código e documentação podem ser publicados no GitHub público; demo e 5Z podem ser distribuídos como artefatos públicos somente após registrar uma URL real e testar o download. O pacote restrito permanece local até armazenamento privado com autenticação e controle de identidade.

Após commit e push, atualize este arquivo com novo commit, URL do commit, resultado do push e URLs reais dos artefatos, sem preencher campos com links inventados.
