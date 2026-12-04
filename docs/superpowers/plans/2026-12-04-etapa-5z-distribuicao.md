# Etapa 5Z Distribuição Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Criar uma camada somente leitura e um pacote transportável 5Z para consumo frontend/backend da Inteligência Administrativa, integrando 5V e 5X sem alterar os artefatos originais.

**Architecture:** `consumir_inteligencia_administrativa_5z.py` carrega somente os 19 Parquets do bundle 5Z e concentra filtros, contratos, respostas vazias e dossiês. `empacotar_distribuicao_inteligencia_administrativa_5z.py` copia os artefatos de origem para uma versão nova, inclui documentação/scripts/testes de consumo, gera manifestos/checksums e cria um ZIP validado. O motor 5Y é representado como bloqueado no pacote frontend; nenhum `.joblib` é carregado ou copiado.

**Tech Stack:** Python 3.12, pandas, pyarrow, pathlib, json, hashlib, zipfile, unittest; sem dependências novas.

**Spec:** `docs/superpowers/specs/2026-12-04-etapa-5z-distribuicao-design.md`

## Global Constraints

- Utilizar exclusivamente a denominação “Inteligência Administrativa”.
- Não modificar, reconstruir ou sobrescrever os Parquets 5V/5X originais.
- Não incluir dados fiscais, caches, ambientes virtuais, credenciais ou modelos `.joblib` no pacote frontend.
- Não treinar, recoletar, desserializar `.joblib`, inventar previsões ou fabricar cenários.
- Não executar commit ou push.
- Corrigir problemas somente na nova camada 5Z.

## Review Focus

- Instrumento sem previsão retrospectiva: deve retornar `INDISPONIVEL`, nunca duração zero; coberto por `test_missing_prediction_is_explicit`.
- Termo de compromisso: deve continuar sem previsão e aparecer como modalidade histórica não modelada; coberto por `test_unmodeled_modality_is_explicit`.
- Relações um-para-muitos: consultas de histórico não podem duplicar instrumentos; coberto por `test_join_cardinality_is_preserved`.
- Inferência 5Y: deve retornar `BLOQUEADO` sem importar/carregar `.joblib`; coberto por `test_experimental_inference_is_blocked_without_joblib`.
- Reempacotamento: uma versão existente não pode ser sobrescrita e o ZIP deve ser validável; coberto por `test_package_manifest_and_zip_integrity`.

### Task 1: Contrato e consumidor 5Z

**Files:**
- Create: `scripts/consumir_inteligencia_administrativa_5z.py`
- Test: `tests/test_distribuicao_inteligencia_administrativa_5z.py`

**Interfaces:**
- Produces `load_bundle(bundle_dir: Path | str) -> DistributionBundle`.
- Produces `listar_municipios(bundle: DistributionBundle, codigo_ibge: str | None = None) -> list[dict]`.
- Produces `listar_modalidades(bundle: DistributionBundle, modalidade: str | None = None) -> list[dict]`.
- Produces `listar_instrumentos(bundle: DistributionBundle, municipio: str | None = None, modalidade: str | None = None, limit: int | None = None) -> list[dict]`.
- Produces `consultar_historico_instrumento(bundle: DistributionBundle, id_instrumento: str) -> dict`.
- Produces `consultar_indicadores_administrativos(bundle: DistributionBundle, municipio: str | None = None, modalidade: str | None = None) -> list[dict]`.
- Produces `consultar_referencia_estadual(bundle: DistributionBundle, modalidade: str | None = None, evento: str | None = None, metodo: str | None = None) -> list[dict]`.
- Produces `consultar_predicao_historica(bundle: DistributionBundle, id_instrumento: str, partition: str | None = None) -> dict`.
- Produces `consultar_cobertura_preditiva(bundle: DistributionBundle, municipio: str | None = None, modalidade: str | None = None) -> list[dict]`.
- Produces `prever_tempo_administrativo(bundle: DistributionBundle, payload: dict) -> dict` with `status == "BLOQUEADO"`.
- Produces `gerar_dossie_administrativo(bundle: DistributionBundle, municipio: str, modalidade: str, id_instrumento: str | None = None) -> dict`.

- [ ] **Step 1: Write failing tests** for loading the 19 tables, municipality/modalities, instrument filters, history, indicators, state reference, retrospective prediction, coverage, empty results, unmodeled modality, no duplicate instruments, blocked inference and dossier separation.
- [ ] **Step 2: Run the focused tests** with the existing x64 environment and confirm import/attribute failures before implementation.
- [ ] **Step 3: Implement the read-only bundle loader and query functions** using only Parquet reads, official identifiers and JSON-safe scalar conversion. Preserve one-to-many lists inside a single instrument dossier and return explicit statuses for unavailable data.
- [ ] **Step 4: Run the focused consumer tests** and confirm all pass without writes, network calls, model imports or `.joblib` loading.

### Task 2: Distribution documentation and contract sources

**Files:**
- Create: `docs/distribuicao_5z/CONTRATO_CONSUMO_INTELIGENCIA_ADMINISTRATIVA.md`
- Create: `docs/distribuicao_5z/CONTRATO_CONSUMO_INTELIGENCIA_ADMINISTRATIVA.json`
- Create: `docs/distribuicao_5z/DICIONARIO_DADOS.md`
- Create: `docs/distribuicao_5z/MAPA_RELACIONAMENTOS.md`
- Create: `docs/distribuicao_5z/LIMITACOES_CIENTIFICAS.md`
- Create: `docs/distribuicao_5z/GUIA_INTEGRACAO_BACKEND.md`
- Create: `docs/distribuicao_5z/README_ENTREGA_FRONTEND.md`
- Create: `docs/distribuicao_5z/MATRIZ_PRONTIDAO_FUNCIONALIDADES.md`
- Create: `docs/distribuicao_5z/RELATORIO_VALIDACAO_5Z.md`
- Create: `docs/distribuicao_5z/exemplos/*.json`

**Interfaces:** Documentation names and statuses must match Task 1 functions and the package manifest.

- [ ] **Step 1: Add contract fixtures** with every operation, required/optional parameters, response status, source Parquet, version and empty/error behavior.
- [ ] **Step 2: Add documentation** describing 5V/5W/5X/5Y provenance, keys, units, 223/194/29/171 denominators, retrospective prediction, blocked inference and unavailable scenarios.
- [ ] **Step 3: Add JSON examples** for municipality with prediction, municipality without prediction, observed transitions and unmodeled modality.
- [ ] **Step 4: Validate documentation fixtures** as UTF-8 JSON and ensure no fiscal/GOV/IFES content is introduced.

### Task 3: Versioned packager and integrity artifacts

**Files:**
- Create: `scripts/empacotar_distribuicao_inteligencia_administrativa_5z.py`
- Modify: `tests/test_distribuicao_inteligencia_administrativa_5z.py`

**Interfaces:**
- Produces `build_distribution(root: Path | str, output_root: Path | str, version: str = "5z_20261204") -> Path`.
- Produces `write_manifest(package_dir: Path) -> dict`.
- Produces `write_checksums(package_dir: Path) -> Path`.
- Produces `create_zip(package_dir: Path, zip_path: Path | None = None) -> Path`.
- Package layout: `administrativo/`, `preditivo/`, `contratos/`, `exemplos/`, `scripts/`, `testes/`, `documentacao/`, `manifestos/`.

- [ ] **Step 1: Extend failing tests** for 14+5 Parquet count, original hash preservation, no `.joblib`, manifest record counts, checksums, package version immutability, ZIP readability and ZIP SHA-256.
- [ ] **Step 2: Run packager tests** against a temporary output root and confirm missing implementation failures.
- [ ] **Step 3: Implement packaging** with explicit source paths, `copy2`, no overwrite of existing version, manifest metadata, Parquet row counts, dependencies, test summary and SHA-256 files. Exclude fiscal inputs, caches, virtual environments, `.git` and `.joblib`.
- [ ] **Step 4: Run packager tests** and confirm the temporary package and ZIP pass all integrity assertions.

### Task 4: Build the real 5Z distribution and validate end-to-end

**Files:**
- Create: `dados/distribuicao/inteligencia_administrativa/versoes/5z_20261204/` (generated package)
- Create: `dados/distribuicao/inteligencia_administrativa/versoes/5z_20261204.zip`
- Create: `docs/distribuicao_5z/RELATORIO_VALIDACAO_5Z.md` (updated with actual results)

- [ ] **Step 1: Run the consumer and packager tests** with the existing local environment; expected: all 5Z tests pass.
- [ ] **Step 2: Build the real package** from the original 5V/5X paths without invoking their builders or modifying them.
- [ ] **Step 3: Run the end-to-end examples** for available and unavailable predictions, term of commitment and dossier serialization.
- [ ] **Step 4: Recompute source/package hashes and validate ZIP** with `zipfile.testzip()`; expected: 19/19 Parquets, no mismatches, no `.joblib`, ZIP readable.
- [ ] **Step 5: Run `git diff --stat`, `git status --short`, `compileall` and the full focused 5Z test file**; record modified/untracked status without commit or push.
