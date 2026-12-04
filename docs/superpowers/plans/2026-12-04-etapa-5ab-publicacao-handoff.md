# Etapa 5AB publicação e handoff Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publicar com segurança a continuidade da Inteligência Administrativa, validar os artefatos 5Z/5AA e entregar documentação recuperável para outra máquina e para frontend/backend.

**Architecture:** O GitHub público receberá apenas código, testes, contratos, documentação e manifestos não sensíveis, selecionados por caminho explícito. Os ZIPs imutáveis serão verificados por SHA-256 e referenciados no handoff; o pacote 5AA restrito não será enviado a destino público. A publicação Git será concluída por commit e push normal, seguida de verificação do HEAD remoto.

**Tech Stack:** Git, PowerShell, Python 3.12 x64 do ambiente 5Y, unittest, ZIP/SHA-256, Markdown e JSON.

**Spec:** `docs/superpowers/specs/2026-12-04-etapa-5ab-publicacao-handoff-design.md` e a especificação 5AB fornecida pelo usuário.

## Global Constraints

- Produto oficial: **Inteligência Administrativa**; não usar “Inteligência GOV”.
- Não modificar Data Marts, Parquets originais, modelos `.joblib` ou ZIPs 5Z/5AA existentes.
- Não publicar o pacote restrito em repositório público, Release pública, link anônimo ou armazenamento sem controle de acesso.
- Não incluir dados fiscais, SICONFI, CAPAG, TSE, emendas ou TED/MPA.
- Não usar `git add .`, `git reset`, `git clean`, force push ou sobrescrita de histórico.
- Não declarar validação prospectiva nem inventar endpoints HTTP ou URLs de artefatos.
- Preservar versões 5V `5v1a9e3b7d5f0c2e6a8b`, 5X `5x1a9e3b7d5f0c2e6a8b`, 5Z `5z_20261204_r2` e 5AA `5aa_mvp_preditivo_20261204_r7`.

## Review Focus

- Arquivo não relacionado TED/MPA ou fiscal entrando no commit — teste: manifesto de stage e inspeção de cada caminho staged (Task 5).
- Segredo em código/documentação/manifesto — teste: varredura por padrões de credencial sem imprimir valores (Task 1).
- Hash/estrutura de ZIP divergente — teste: verificação independente dos três ZIPs (Task 2).
- Guia prometendo import relativo ou dependência inexistente — teste: teste de restauração em diretório temporário e comandos do guia (Task 3).
- Pacote restrito indo para destino público — teste: política de publicação e ausência de `.joblib` no conjunto público (Task 4).

---

### Task 1: Auditoria de estado e seleção segura

**Files:**
- Create: `docs/continuidade_2026/manifesto_publicacao_5ab.json`
- Test: comandos Git e varredura de segredos, sem alterar arquivos.

**Interfaces:**
- Consumes: estado Git local/remoto, lista de arquivos não rastreados e especificações 5V–5AA.
- Produces: inventário classificatório, lista explícita de stage e estado `PUBLICACAO_RESTRITA_PENDENTE`.

- [ ] **Step 1: Capturar auditoria Git**

Run: `git status --short`, `git branch --show-current`, `git log -5 --oneline`, `git remote -v`, `git diff --stat`, `git ls-files --others --exclude-standard`, `git status --ignored --short`, `git ls-remote origin refs/heads/feature/transferegov-historico-execucao`.

Expected: branch `feature/transferegov-historico-execucao`, HEAD remoto identificável e nenhum arquivo modificado tratado como pertencente ao escopo sem inspeção.

- [ ] **Step 2: Classificar candidatos**

Classificar somente caminhos relacionados a 5V/5W/5X/5Y/5Z/5AA, contratos, testes e documentação como publicáveis; classificar fiscal/SICONFI/TED/MPA, temporários, caches e ambientes como excluídos.

- [ ] **Step 3: Varredura de segurança**

Run: varredura dos candidatos por `.env`, chaves, tokens, senhas, URLs autenticadas e credenciais.

Expected: zero achados publicáveis; nenhum segredo deve aparecer no relatório.

- [ ] **Step 4: Escrever manifesto**

Registrar contagens, exclusões, destinos previstos, visibilidade pública do repositório e pendência do pacote restrito em `manifesto_publicacao_5ab.json`.

### Task 2: Validação independente dos artefatos

**Files:**
- Create: `docs/continuidade_2026/MAPA_ARTEFATOS_PUBLICADOS.md`
- Modify: `docs/continuidade_2026/manifesto_publicacao_5ab.json`

**Interfaces:**
- Consumes: ZIPs 5Z r2, 5AA r7 restrito e 5AA r7 demonstrativo.
- Produces: hashes, tamanhos, estruturas, checksums internos e política de acesso documentados.

- [ ] **Step 1: Recalcular SHA-256**

Run: `Get-FileHash` para os três ZIPs.

Expected: 5Z `a73eba0aa659ba740f5fd5cc2ab56dab3cdd52ba5b603420c11687588ff82402`; 5AA restrito `8c7e2d317290925617e403940d906de9196ee1ee3d4c0025e5a547f3493b3bf3`; demo `60eb6be5e6e296fc92457fa6ed26912cd8b417787f848b9cff3b7ef45688bfad`.

- [ ] **Step 2: Verificar estrutura e checksums**

Verificar manifestos, sidecars, contagens e zero divergências internas; confirmar 2 `.joblib` apenas no restrito e zero no demo.

- [ ] **Step 3: Registrar acesso**

Documentar caminhos locais, URLs somente quando realmente obtidas, `PUBLICACAO_RESTRITA_PENDENTE` e instruções de transferência autenticada.

### Task 3: Documentação de continuidade e handoff

**Files:**
- Create: `docs/continuidade_2026/CONTINUIDADE_INTELIGENCIA_ADMINISTRATIVA_5AB.md`
- Create: `docs/continuidade_2026/README_MVP_INTELIGENCIA_ADMINISTRATIVA.md`
- Create: `docs/continuidade_2026/HANDOFF_FRONTEND_BACKEND_INTELIGENCIA_ADMINISTRATIVA.md`
- Create: `docs/continuidade_2026/GUIA_RESTAURACAO_OUTRA_MAQUINA.md`
- Create: `docs/continuidade_2026/MATRIZ_FUNCIONALIDADES_MVP.md`
- Create: `docs/continuidade_2026/LIMITACOES_CIENTIFICAS_MVP.md`
- Create: `docs/continuidade_2026/RELATORIO_PUBLICACAO_5AB.md`

**Interfaces:**
- Consumes: contratos 5Z/5AA, scripts, hashes e resultados confirmados.
- Produces: comandos relativos/configuráveis para clone, extração, testes, consumo 5Z, replay e inferência controlada.

- [ ] **Step 1: Documentar arquitetura e recuperação**

Incluir versões, caminhos relativos, dependências, comandos Windows x64/ARM64, limitações de `.joblib`, arquivos ainda exclusivos da máquina original e não repetição de experimentos.

- [ ] **Step 2: Documentar handoff**

Separar funcionalidades `DISPONIVEL`, `DISPONIVEL_COM_RESTRICOES`, `EXPERIMENTAL`, `DEMONSTRATIVO`, `BLOQUEADO` e `NAO_VALIDADO`; usar contratos existentes e não criar endpoints fictícios.

- [ ] **Step 3: Documentar ciência e segurança**

Registrar M1/M2, métricas, PIT, cenários nulos, validação prospectiva indisponível, política do pacote restrito e exclusões do commit.

### Task 4: Correções mínimas de portabilidade e testes

**Files:**
- Modify only if verification identifies a concrete issue: `docs/distribuicao_5aa/*`, `docs/distribuicao_5z/*`, import examples or new integration docs.
- Create if needed: `tests/test_publicacao_5ab.py`

- [ ] **Step 1: Compare imports/documentação**

Confirm imports funcionam no worktree e nos pacotes; se houver divergência, corrigir apenas documentação/código novo e não sobrescrever r7.

- [ ] **Step 2: Execute testes em diretório temporário**

Testar leitura do demo, consultas 5Z, manifestos e replay sem desserializar modelos; testar restrito somente no ambiente x64 autorizado.

- [ ] **Step 3: Registrar incompatibilidades**

Se ARM64 não puder carregar `.joblib`, documentar como condição de execução sem alterar a validação científica.

### Task 5: Stage explícito, commit e push

**Files:** apenas os caminhos aprovados no manifesto de publicação.

- [ ] **Step 1: Gerar lista de stage**

Usar `git add -- <lista explícita>` somente para código, testes, docs, contratos, manifestos e guias da Inteligência Administrativa.

- [ ] **Step 2: Inspecionar stage**

Run: `git diff --cached --name-status`, `git diff --cached --stat`, `git diff --cached --check`, inspeção de segredos no stage.

Expected: nenhum TED/MPA, fiscal, SICONFI, `.joblib`, ZIP grande ou cache no stage.

- [ ] **Step 3: Rodar suíte autorizada**

Run: `python -m unittest tests.test_distribuicao_inteligencia_administrativa_5z tests.test_modelagem_inferencia_inteligencia_administrativa_5y tests.test_servico_inferencia_inteligencia_administrativa_5aa tests.test_resultados_5aa tests.test_integracao_5aa tests.test_empacotamento_5aa -v`.

- [ ] **Step 4: Commit**

Run: `git commit -m "feat: publica continuidade e MVP preditivo da inteligencia administrativa"`.

- [ ] **Step 5: Push normal**

Run: `git push origin feature/transferegov-historico-execucao`.

Expected: sem force push; se remoto divergir, interromper a publicação Git sem descartar o trabalho.

### Task 6: Verificação pós-publicação e relatório

**Files:**
- Modify: `docs/continuidade_2026/RELATORIO_PUBLICACAO_5AB.md`

- [ ] **Step 1: Confirmar HEAD remoto**

Run: `git rev-parse HEAD`, `git ls-remote origin refs/heads/feature/transferegov-historico-execucao`.

Expected: hashes idênticos.

- [ ] **Step 2: Revalidar arquivos publicados**

Confirmar ausência de segredos, presença dos documentos e ausência de artefatos excluídos no commit.

- [ ] **Step 3: Reportar classificação**

Usar `PUBLICACAO_COMPLETA` somente se todos os destinos, inclusive restrito, forem verificados; caso contrário usar `PUBLICACAO_PARCIAL_CONTROLADA` e listar exatamente a pendência.
