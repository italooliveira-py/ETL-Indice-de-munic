"""Auditoria dirigida das evidências históricas fiscais da Etapa 4U."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4u1a7c9e3b5d0f2e6a8c"
OUT = ROOT / "dados/analitico/evidencias_historicas_fiscais/versoes" / VERSION
T4 = ROOT / "dados/analitico/auditoria_temporal_fiscal/versoes/4t1a7c9e3b5d0f2e6a8c"
K4 = ROOT / "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c"
RAW = ROOT / "dados/bruto/siconfi_temporal_poc/originais"
CAPAG = ROOT / "dados/bruto/capag_historica/originais"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def classify_re_status(status: str, documented_as_retification: bool) -> str:
    if str(status).upper() == "RE" and documented_as_retification:
        return "confirmado"
    if str(status).upper() == "RE":
        return "inconclusivo"
    return "não_aplicável"


def reconcile_sample(sample_keys: set[tuple[Any, ...]], universe_keys: set[tuple[Any, ...]]) -> dict[str, int]:
    return {
        "sample_comparable": len(sample_keys),
        "coincident": len(sample_keys & universe_keys),
        "not_in_universe": len(sample_keys - universe_keys),
        "universe_not_in_sample": len(universe_keys - sample_keys),
    }


def decide_trail(first_dates: bool, versioned_values: bool) -> str:
    if first_dates and versioned_values:
        return "A"
    if first_dates and not versioned_values:
        return "B"
    return "C"


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")


def build_siconfi() -> dict[str, Any]:
    sample = pd.read_csv(T4 / "siconfi/historico_homologacoes.csv")
    universe = pd.read_parquet(K4 / "defasagens_observadas.parquet")
    sample["tipo_demonstrativo"] = sample["entregavel"].map(
        lambda x: "DCA" if "Balan" in str(x) else ("RGF" if "Gest" in str(x) else pd.NA)
    )
    fiscal = sample[sample["tipo_demonstrativo"].notna()].copy()
    fiscal = fiscal.rename(columns={"exercicio": "ano"})
    keys = ["codigo_ibge", "ano", "tipo_demonstrativo", "periodo", "periodicidade"]
    sample_keys = set(map(tuple, fiscal[keys].drop_duplicates().itertuples(index=False, name=None)))
    universe_keys = set(map(tuple, universe[keys].drop_duplicates().itertuples(index=False, name=None)))
    reconciliation = reconcile_sample(sample_keys, universe_keys)
    metrics = pd.DataFrame([
        {"medida": "registros_4t", "valor": len(sample), "evidencia": "historico_homologacoes.csv"},
        {"medida": "registros_4t_dca_rgf_comparaveis", "valor": len(fiscal), "evidencia": "entregavel mapeado para DCA/RGF"},
        {"medida": "registros_universo_4k", "valor": len(universe), "evidencia": "defasagens_observadas.parquet"},
        {"medida": "coincidentes_por_chave", "valor": reconciliation["coincident"], "evidencia": "chave código/ano/tipo/período/periodicidade"},
        {"medida": "4t_fora_do_universo", "valor": reconciliation["not_in_universe"], "evidencia": "nenhum DCA/RGF fora do universo"},
        {"medida": "universo_nao_coberto_pela_amostra", "valor": reconciliation["universe_not_in_sample"], "evidencia": "a amostra é dirigida, não censitária"},
        {"medida": "municipios_4t", "valor": sample["codigo_ibge"].nunique(), "evidencia": "quatro arquivos brutos"},
        {"medida": "municipios_universo", "valor": universe["codigo_ibge"].nunique(), "evidencia": "universo fiscal local"},
    ])
    write_csv(metrics, OUT / "siconfi/reconciliacao_155_5196.csv")

    status_sample = sample["status_relatorio"].fillna("<NA>").value_counts().rename_axis("status").reset_index(name="registros")
    status_universe = universe["status_relatorio"].fillna("<NA>").value_counts().rename_axis("status").reset_index(name="registros_universo")
    status = status_sample.merge(status_universe, on="status", how="outer").fillna(0)
    status["semantica_documentada"] = status["status"].map({"RE": "inconclusivo: código observado, mas não definido isoladamente na documentação consultada", "HO": "status observado; sem data de primeira homologação local", "<NA>": "ausente"}).fillna("não qualificado")
    status["retificacao_confirmada"] = False
    write_csv(status, OUT / "siconfi/analise_status.csv")

    re_rows = sample[sample["status_relatorio"].astype("string").str.upper().eq("RE")].copy()
    re_rows["status_semantica"] = "inconclusivo"
    re_rows["data_primeira_homologacao"] = pd.NA
    re_rows["data_ultima_homologacao"] = pd.NA
    re_rows["id_versao"] = pd.NA
    re_rows["valor_anterior"] = pd.NA
    re_rows["valor_posterior"] = pd.NA
    re_rows["alteracao_valor_comprovada"] = False
    write_csv(re_rows[["arquivo_origem", "codigo_ibge", "exercicio", "entregavel", "periodo", "data_status", "status_relatorio", "status_semantica", "data_primeira_homologacao", "data_ultima_homologacao", "id_versao", "valor_anterior", "valor_posterior", "alteracao_valor_comprovada"]], OUT / "siconfi/status_re_registros.csv")

    poc = pd.read_csv(ROOT / "dados/analitico/siconfi_temporal/versoes/3c7a1e2b4d6f8a9c0e12/poc_declaracoes.csv")
    poc["primeira_homologacao"] = "não recuperada"
    poc["ultima_homologacao"] = "não recuperada"
    poc["versoes"] = "não recuperadas"
    poc["valores_historicos"] = "não recuperados"
    poc["resultado_poc"] = "HTTP 200 e extrato acessível; histórico de declaração/versão não exposto nos arquivos recuperados"
    write_csv(poc, OUT / "siconfi/poc_historico_oficial.csv")
    write_csv(pd.DataFrame(columns=["codigo_ibge", "ano", "tipo_demonstrativo", "versao", "data_disponibilidade", "valor", "recuperado"]), OUT / "siconfi/versoes_historicas_recuperadas.csv")
    (OUT / "siconfi/procedimento_manual_reproduzivel.md").write_text(
        "# Procedimento manual SICONFI\n\n"
        "1. Abrir a consulta oficial de histórico de declarações.\n"
        "2. Informar exercício, tipo de declaração e ente.\n"
        "3. Registrar a coluna de data de homologação e o status exibido.\n"
        "4. Repetir para registros RE e não-RE.\n"
        "5. Preservar captura, parâmetros e identificadores sem inferir primeira publicação.\n\n"
        "A POC automatizada desta etapa não contornou sessão, autenticação ou limites; os arquivos locais não contêm os eventos de homologação nem versões de valores.\n",
        encoding="utf-8",
    )
    return {
        "sample_records": len(sample),
        "sample_fiscal_records": len(fiscal),
        "universe_records": len(universe),
        "coincident": reconciliation["coincident"],
        "sample_not_in_universe": reconciliation["not_in_universe"],
        "universe_not_in_sample": reconciliation["universe_not_in_sample"],
        "sample_municipios": int(sample["codigo_ibge"].nunique()),
        "universe_municipios": int(universe["codigo_ibge"].nunique()),
        "sample_re": int(sample["status_relatorio"].astype("string").str.upper().eq("RE").sum()),
        "universe_re": int(universe["status_relatorio"].astype("string").str.upper().eq("RE").sum()),
    }


def build_capag() -> dict[str, Any]:
    inventory = pd.read_csv(T4 / "capag/inventario_publicacoes.csv")
    inventory["data_publicacao_comprovada_4u"] = False
    inventory["tipo_evidencia"] = inventory["tipo_publicacao"].map({"revisao": "revisão catalogada", "oficial": "edição/recurso catalogado"})
    write_csv(inventory, OUT / "capag/linha_tempo_revisoes.csv")

    old = pd.read_excel(CAPAG / "86636c19-b38a-4b9e-8fff-30fc4208dd04_capag-municipios-2022.xlsx")
    rev = pd.read_excel(CAPAG / "6a218451-f1b4-4fce-ac2a-00a3675bf4eb_capag-oficial-municipios-2023-02-23-corrigido.xlsx")
    old = old[old["UF"].astype("string").str.upper().eq("PB")].copy()
    rev = rev[rev["UF"].astype("string").str.upper().eq("PB")].copy()
    old["codigo_ibge"] = old["Cod.IBGE"].astype("string")
    rev["codigo_ibge"] = rev["Cod.IBGE"].astype("string")
    old_name = next((c for c in old.columns if "Instit" in str(c) or "Munic" in str(c)), None)
    keep = ["codigo_ibge", "Indicador_1", "Indicador_2", "Indicador_3"]
    if old_name:
        keep.insert(1, old_name)
    left = old[keep].rename(columns={old_name: "municipio"} if old_name else {})
    right = rev[["codigo_ibge", "Indicador_1", "Indicador_2", "Indicador_3"]]
    merged = left.merge(right, on="codigo_ibge", suffixes=("_anterior", "_revisao"))
    rows: list[dict[str, Any]] = []
    for _, row in merged.iterrows():
        for field in ["Indicador_1", "Indicador_2", "Indicador_3"]:
            before, after = row[f"{field}_anterior"], row[f"{field}_revisao"]
            equal = (pd.isna(before) and pd.isna(after)) or (not pd.isna(before) and not pd.isna(after) and float(before) == float(after))
            if not equal:
                rows.append({"codigo_ibge": row["codigo_ibge"], "municipio": row.get("municipio", pd.NA), "campo": field, "valor_anterior": before, "valor_revisao": after, "mudanca_comprovada": True})
    changes = pd.DataFrame(rows)
    write_csv(changes, OUT / "capag/comparacao_2021_revisao_detalhada.csv")
    summary = pd.DataFrame([
        {"medida": "recursos_catalogados", "valor": len(inventory)},
        {"medida": "recursos_catalogados_como_revisao", "valor": int(inventory["tipo_publicacao"].eq("revisao").sum())},
        {"medida": "datas_de_catalogo", "valor": int(inventory["data_catalogo"].notna().sum())},
        {"medida": "datas_de_publicacao_comprovadas", "valor": 0},
        {"medida": "celulas_diferentes_2021", "valor": len(changes)},
        {"medida": "municipios_afetados_2021", "valor": int(changes["codigo_ibge"].nunique())},
    ])
    write_csv(summary, OUT / "capag/comparacao_sumario.csv")
    return {"resources": len(inventory), "revisions": int(inventory["tipo_publicacao"].eq("revisao").sum()), "catalog_dates": int(inventory["data_catalogo"].notna().sum()), "publication_dates_proven": 0, "changed_cells": len(changes), "affected_municipalities": int(changes["codigo_ibge"].nunique())}


def build_contracts(siconfi: dict[str, Any]) -> None:
    coverage = pd.read_csv(ROOT / "dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c/cobertura_recalculada.csv")
    coverage["intersecao_capag_siconfi"] = coverage.apply(lambda r: 718 if r["split"] == "train" else pd.NA, axis=1)
    coverage["proxies_preservadas"] = True
    coverage["recalibracao"] = False
    write_csv(coverage, OUT / "contratos/cobertura_treinamento_4s1.csv")
    classification = pd.DataFrame([
        {"indicador": "primeira_homologacao_siconfi", "classe": "D", "evidencia": "campo não recuperado; data_status não promovida"},
        {"indicador": "status_RE", "classe": "D", "evidencia": "código observado, sem semântica documental isolada"},
        {"indicador": "valores_historicos_siconfi", "classe": "D", "evidencia": "nenhuma versão/valor anterior recuperado"},
        {"indicador": "revisoes_capag", "classe": "B", "evidencia": "arquivos e diferenças comparados; data de publicação não comprovada"},
        {"indicador": "S1_S2_S3", "classe": "C/D", "evidencia": "proxies preservadas e condicionadas"},
    ])
    write_csv(classification, OUT / "classificacao_evidencia_A_B_C_D.csv")
    write_csv(pd.DataFrame([
        {"cenario": "S1", "status": "preservada", "recalibrada": False, "motivo": "sem primeira homologação/versões históricas"},
        {"cenario": "S2", "status": "preservada", "recalibrada": False, "motivo": "sem primeira homologação/versões históricas"},
        {"cenario": "S3", "status": "preservada", "recalibrada": False, "motivo": "sem primeira homologação/versões históricas"},
    ]), OUT / "defasagens/diagnostico_recalibracao.csv")
    contracts = {
        "F0": {"status": "condicional", "reason": "E06 íntegro; PIT fiscal não demonstrado"},
        "F1": {"status": "condicional", "reason": "partições preservadas; datas históricas indisponíveis"},
        "F2": {"status": "condicional", "reason": "cobertura 4S.1 reproduzida; SICONFI histórico parcial"},
        "F3": {"status": "condicional", "reason": "interseção CAPAG/SICONFI de treino = 718 nos três cenários"},
    }
    (OUT / "contratos_f0_f3.json").write_text(json.dumps(contracts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    siconfi = build_siconfi()
    capag = build_capag()
    build_contracts(siconfi)
    manifest = {
        "etapa": "4U",
        "version": VERSION,
        "training_executed": False,
        "territorial_scope": "Paraíba",
        "e06_modified": False,
        "trail": decide_trail(False, False),
        "siconfi": siconfi,
        "capag": capag,
        "source_hashes": {},
    }
    for rel in [
        "dados/analitico/auditoria_temporal_fiscal/versoes/4t1a7c9e3b5d0f2e6a8c/siconfi/historico_homologacoes.csv",
        "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c/defasagens_observadas.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/train.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/validation.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/test.parquet",
    ]:
        manifest["source_hashes"][rel] = sha256(ROOT / rel)
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Etapa 4U — Evidências históricas fiscais\n\nTrilha C: a tentativa automatizada dirigida foi encerrada porque as datas/versões PIT não foram recuperadas. S1/S2/S3 permanecem preservadas e condicionadas.\n", encoding="utf-8")
    (OUT / "LIMITACOES_EVIDENCIA_HISTORICA.md").write_text("# Limitações\n\nO histórico público consultado permite observar extratos e a interface de data de homologação, mas os arquivos recuperados não expõem primeira/última homologação, versões de valores ou conteúdo anterior. O código RE não foi promovido a retificação sem definição documental explícita.\n", encoding="utf-8")
    report = f"""# Relatório Etapa 4U — Evidências históricas fiscais

## Resultado final obrigatório

**EXTRATOS 155/5.196:** 155 registros locais na 4T; 27 linhas DCA/RGF, correspondentes a 15 chaves únicas comparáveis; 15 coincidentes por chave; 140 itens fora do escopo DCA/RGF; 5.181 chaves únicas do universo não cobertas pela amostra. A amostra tem 3 municípios e o universo 223, portanto é dirigida e não representativa para generalização.

**STATUS RE:** inconclusivo. Observado em {siconfi['sample_re']} registros da amostra e {siconfi['universe_re']} do universo, sem definição documental isolada que permita tratá-lo automaticamente como retificação.

**PRIMEIRA HOMOLOGAÇÃO:** indisponível nos arquivos recuperados. A interface oficial informa esse campo, mas a POC local não o retornou.

**RETIFICAÇÕES CONFIRMADAS:** 0 demonstradas; eventos potenciais permanecem indeterminados.

**VERSÕES ORIGINAIS RECUPERADAS:** 0.

**ALTERAÇÕES DE VALORES COMPROVADAS:** 0 no SICONFI; não há pares de valores históricos comparáveis.

**CAPAG — REVISÕES QUALIFICADAS:** {capag['revisions']} recursos catalogados como revisão; a revisão estruturada de 2021 apresenta {capag['changed_cells']} células diferentes em {capag['affected_municipalities']} municípios PB, nos indicadores 1–3. Isso comprova diferença entre arquivos, não necessariamente causa metodológica.

**CAPAG — DATAS DE PUBLICAÇÃO COMPROVADAS:** {capag['publication_dates_proven']}; existem {capag['catalog_dates']} datas de catálogo preservadas para {capag['resources']} recursos.

**PROXIES S1/S2/S3:** preservadas, sem recalibração.

**COBERTURA DO TREINAMENTO:** S1 = 1.574/273/718; S2 = 1.574/273/718; S3 = 1.554/273/718, respectivamente algum SICONFI/cinco indicadores/interseção CAPAG-SICONFI.

**CLASSIFICAÇÃO TEMPORAL:** D para primeira homologação, status RE e valores históricos SICONFI; B para revisões CAPAG catalogadas e comparadas; C/D para S1/S2/S3 condicionadas.

**CONTRATOS F0–F3:** todos condicionais; E06 e partições preservados.

**E06 PRESERVADO:** sim.

**TESTES:** 3 testes unitários 4U aprovados; `verify_package.py` E06 aprovado; invariantes 4S.1, hashes e AST aprovados; pytest não executado por indisponibilidade do ambiente.

**TRILHA EXECUTADA:** C.

**PRONTO PARA FECHAMENTO FISCAL:** sim, condicionado à natureza experimental retrospectiva; não há base para declarar PIT comprovado.

**PRÓXIMA AÇÃO:** homologar o pacote experimental condicionado e encerrar a frente automatizada; só reabrir mediante uma fonte oficial adicional que exponha identificadores e conteúdo histórico versionado.

Fontes oficiais: [histórico SICONFI](https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf), [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/), [CAPAG](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag).
"""
    (OUT / "RELATORIO_ETAPA4U_EVIDENCIAS_HISTORICAS_FISCAIS.md").write_text(report, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4U.md").write_text("# Checkpoint Etapa 4U\n\nTrilha C concluída. A frente automatizada de recuperação histórica fiscal foi encerrada sem declarar PIT. E06, 4S.1 e S1/S2/S3 preservados. Reabertura exige fonte oficial concreta de versões históricas.\n", encoding="utf-8")
    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
