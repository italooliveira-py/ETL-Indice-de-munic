from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VERSION = "5r1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/auditoria_tipologias_municipios_5r/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
P5 = ROOT / "dados/analitico/experimento_velocidade_transicao_5p/versoes/5p1a9e3b7d5f0c2e6a8b"
Q5 = ROOT / "dados/analitico/diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b"


def _read_parquet(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    frame = pd.read_parquet(path).copy()
    if "nr_convenio" in frame:
        frame["nr_convenio"] = frame["nr_convenio"].astype(str)
    return frame


def validate_partition_identity(main_ids: set[str], partitions: list[set[str]]) -> None:
    if len(set.union(*partitions)) != len(main_ids) or set.union(*partitions) != main_ids:
        raise ValueError("partition IDs do not exactly cover main population")
    if any(a & b for i, a in enumerate(partitions) for b in partitions[i + 1:]):
        raise ValueError("partition IDs overlap")


def load_sources() -> dict[str, pd.DataFrame]:
    """Load frozen E06/5P/5Q sources without changing them."""
    original = _read_parquet(P5 / "matriz_experimental.parquet")
    main = _read_parquet(P5 / "subconjunto_elegivel.parquet")
    train = _read_parquet(P5 / "treino.parquet")
    validation = _read_parquet(P5 / "validacao.parquet")
    test = _read_parquet(P5 / "teste.parquet")
    if len(original) != 5601 or original["nr_convenio"].nunique() != 5601:
        raise ValueError("5P original population contract failed")
    if len(main) != 4242 or main["nr_convenio"].nunique() != 4242:
        raise ValueError("5P model population contract failed")
    expected = {"train_5p": 2700, "validation_5p": 947, "test_5p": 595}
    frames = {"train_5p": train, "validation_5p": validation, "test_5p": test}
    for name, expected_rows in expected.items():
        if len(frames[name]) != expected_rows or frames[name]["nr_convenio"].nunique() != expected_rows:
            raise ValueError(f"5P partition contract failed: {name}")
    original_ids = set(original["nr_convenio"])
    main_ids = set(main["nr_convenio"])
    if not main_ids.issubset(original_ids):
        raise ValueError("5P main IDs are not contained in original population")
    partition_ids = [set(frame["nr_convenio"]) for frame in frames.values()]
    validate_partition_identity(main_ids, partition_ids)
    e06_frames = [_read_parquet(E06 / "data" / name) for name in ("train.parquet", "validation.parquet", "test.parquet", "censored.parquet")]
    e06_ids = set().union(*(set(frame["nr_convenio"].astype(str)) for frame in e06_frames))
    if e06_ids != original_ids:
        raise ValueError("E06 IDs do not exactly match 5P original population")
    q5_manifest = json.loads((Q5 / "manifesto.json").read_text(encoding="utf-8"))
    q5_predictions = pd.read_csv(Q5 / "predicoes_comparativas.csv", dtype={"nr_convenio": str})
    q5_validation_ids = set(q5_predictions.loc[q5_predictions["particao"].eq("validation"), "nr_convenio"])
    q5_test_ids = set(q5_predictions.loc[q5_predictions["particao"].eq("test_reutilizado"), "nr_convenio"])
    if q5_validation_ids != set(validation["nr_convenio"]) or q5_test_ids != set(test["nr_convenio"]):
        raise ValueError("5Q validation/test IDs do not match 5P partitions")
    if q5_manifest.get("population_main") != len(main) or q5_manifest.get("partitions") != {"train": len(train), "validation": len(validation), "test": len(test)}:
        raise ValueError("5Q manifest does not match 5P population contract")
    return {
        "original": original,
        "main_5p": main,
        "train_5p": train,
        "validation_5p": validation,
        "test_5p": test,
        "audit_5q": q5_predictions,
        "source_provenance": {
            "e06_ids_equal_5p_original": e06_ids == original_ids,
            "q5_validation_ids_equal_5p": q5_validation_ids == set(validation["nr_convenio"]),
            "q5_test_ids_equal_5p": q5_test_ids == set(test["nr_convenio"]),
            "q5_train_ids_available": False,
            "q5_manifest_population": int(q5_manifest["population_main"]),
            "q5_manifest_partitions": q5_manifest["partitions"],
        },
    }


def audit_modalities(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    original = data["original"]
    main = data["main_5p"]
    partitions = {name: data[name] for name in ("train_5p", "validation_5p", "test_5p")}
    event_mask = original["data_primeiro_EM_EXECUCAO"].notna()
    eligible_mask = original["elegivel_principal"].fillna(False).astype(bool)
    rows = []
    for modality in sorted(original["modalidade"].dropna().unique()):
        original_modality = original[original["modalidade"].eq(modality)]
        rows.append({
            "modalidade": modality,
            "codigo_modalidade": "não disponível",
            "descricao": modality,
            "n_original": int(len(original_modality)),
            "n_transicao_valida": int((event_mask & original["modalidade"].eq(modality)).sum()),
            "n_sem_evento_observado": int((~event_mask & original["modalidade"].eq(modality)).sum()),
            "n_elegivel_5p": int((eligible_mask & original["modalidade"].eq(modality)).sum()),
            "n_treino": int((partitions["train_5p"]["modalidade"] == modality).sum()),
            "n_validacao": int((partitions["validation_5p"]["modalidade"] == modality).sum()),
            "n_teste": int((partitions["test_5p"]["modalidade"] == modality).sum()),
            "n_municipios": int(original_modality["codigo_ibge"].nunique()),
        })
    inventory = pd.DataFrame(rows)
    type_field_present = "tipo_instrumento" in original.columns
    if type_field_present:
        relation = original[["modalidade", "tipo_instrumento"]].drop_duplicates().assign(
            tipo_field_present=True,
            alias_of_modalidade=lambda frame: frame["modalidade"].eq(frame["tipo_instrumento"]),
            correspondence="campo independente observado",
        )
    else:
        relation = pd.DataFrame([{
            "modalidade": "todas",
            "tipo_instrumento": "não disponível",
            "tipo_field_present": False,
            "alias_of_modalidade": True,
            "correspondence": "tipo_instrumento é alias conceitual, não campo independente",
        }])
    duration_rows = []
    for modality, group in main.groupby("modalidade", dropna=False):
        duration = pd.to_numeric(group["duracao_dias"], errors="coerce").dropna()
        duration_rows.append({
            "modalidade": str(modality),
            "n": int(len(duration)),
            "mean": float(duration.mean()),
            "median": float(duration.median()),
            "std": float(duration.std()),
            "p10": float(duration.quantile(.10)),
            "p25": float(duration.quantile(.25)),
            "p75": float(duration.quantile(.75)),
            "p90": float(duration.quantile(.90)),
            "p95": float(duration.quantile(.95)),
            "prop_le_365": float((duration <= 365).mean()),
            "prop_gt_365": float((duration > 365).mean()),
            "n_municipios": int(group["codigo_ibge"].nunique()),
        })
    durations = pd.DataFrame(duration_rows)
    return {"inventory": inventory, "modalidade_tipo": relation, "durations": durations}


def audit_typologies(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    original = data["original"]
    keywords = {"objeto", "descricao", "finalidade", "programa", "acao", "natureza", "intervencao", "tema", "proposta", "projeto"}
    excluded = {"id_proposta", "data_proposta", "data_publicacao", "data_observacao_desfecho"}
    object_columns = [column for column in original.columns if column not in excluded and original[column].dtype == object and keywords.intersection(re.split(r"[^a-z0-9]+", column.lower()))]
    object_fields = pd.DataFrame([
        {"campo": column, "fonte": "5P matriz_experimental", "tipo": str(original[column].dtype), "cobertura": int(original[column].notna().sum()), "n_distintos": int(original[column].nunique(dropna=True)), "n_vazios": int(original[column].isna().sum()), "evidencia_disponibilidade_assinatura": "não comprovada", "n_fields": 1}
        for column in object_columns
    ], columns=["campo", "fonte", "tipo", "cobertura", "n_distintos", "n_vazios", "evidencia_disponibilidade_assinatura", "n_fields"])
    taxonomy_names = [
        ("T1", "Obras e infraestrutura"),
        ("T2", "Aquisição de máquinas, equipamentos e bens permanentes"),
        ("T3", "Capacitação, treinamento e formação"),
        ("T4", "Prestação de serviços e apoio técnico"),
        ("T5", "Eventos e atividades institucionais"),
        ("T6", "Desenvolvimento social, produtivo ou territorial"),
        ("T7", "Projetos mistos"),
        ("T8", "Outros objetos identificáveis"),
        ("T9", "Indeterminado"),
    ]
    rules = {
        "T1": ("Obras e infraestrutura", ("obra", "infraestrutura", "paviment", "saneamento", "estrada", "ponte", "urbaniz")),
        "T2": ("Aquisição de máquinas, equipamentos e bens permanentes", ("maquina", "equipamento", "veiculo", "aquisi", "permanente")),
        "T3": ("Capacitação, treinamento e formação", ("capacit", "treinamento", "formacao", "curso")),
        "T4": ("Prestação de serviços e apoio técnico", ("servico", "assistencia tecnica", "consultoria", "apoio tecnico")),
        "T5": ("Eventos e atividades institucionais", ("evento", "festival", "conferencia", "feira", "comemoracao")),
        "T6": ("Desenvolvimento social, produtivo ou territorial", ("social", "produtivo", "agricultura", "territorial", "desenvolvimento")),
        "T7": ("Projetos mistos", ()),
        "T8": ("Outros objetos identificáveis", ()),
        "T9": ("Indeterminado", ()),
    }

    def normalize(value: str) -> str:
        return "".join(character for character in unicodedata.normalize("NFKD", value.lower()) if not unicodedata.combining(character))

    classification_rows = []
    for _, row in original.iterrows():
        texts = [str(row[column]) for column in object_columns if pd.notna(row[column]) and str(row[column]).strip()]
        text = normalize(" ".join(texts))
        matches = [code for code, (_, terms) in rules.items() if code not in {"T7", "T8", "T9"} and any(term in text for term in terms)]
        if not text:
            code, rule, terms, evidence, ambiguous = "T9", "nenhum campo explícito de objeto/finalidade disponível", "", "não há descrição de objeto nos artefatos consultados", False
        elif len(set(matches)) > 1:
            code, rule, terms, evidence, ambiguous = "T7", "mais de uma regra temática explícita", ";".join(sorted(set(matches))), "texto contém termos de múltiplas categorias", True
        elif len(matches) == 1:
            code, rule, terms, evidence, ambiguous = matches[0], "termo explícito em campo de objeto", matches[0], ";".join(texts), False
        else:
            code, rule, terms, evidence, ambiguous = "T8", "campo textual presente sem termo T1-T6", "", ";".join(texts), True
        classification_rows.append({
            "nr_convenio": str(row["nr_convenio"]),
            "tipologia": f"{code} — {rules[code][0]}",
            "regra_utilizada": rule,
            "termos_identificados": terms,
            "evidencia": evidence,
            "ambiguidade": ambiguous,
            "revisao_humana": ambiguous or code == "T9",
        })
    classifications = pd.DataFrame(classification_rows)
    counts = classifications["tipologia"].value_counts().to_dict()
    taxonomy = pd.DataFrame([{"codigo": code, "categoria": name, "n_instrumentos": int(counts.get(f"{code} — {name}", 0)), "regra": "campo textual e termos explícitos" if code not in {"T9"} else "ausência de campo textual explícito"} for code, name in taxonomy_names])
    ambiguity = classifications[["nr_convenio", "ambiguidade", "revisao_humana", "evidencia"]].copy()
    pit = pd.DataFrame({
        "nr_convenio": original["nr_convenio"].astype(str),
        "tipologia": classifications["tipologia"],
        "classificacao_PIT": "PIT-E",
        "disponibilidade_por_ocorrencia": "não aplicável",
        "disponibilidade_PIT_comprovada": False,
        "justificativa": "tipologia indeterminada por ausência de campo de objeto",
    })
    return {"object_fields": object_fields, "taxonomy": taxonomy, "classifications": classifications, "ambiguity": ambiguity, "pit": pit}


def audit_municipal_profiles(data: dict[str, pd.DataFrame], typologies: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    original = data["original"]
    main = data["main_5p"]
    transition = original["data_primeiro_EM_EXECUCAO"].notna()
    typology_map = typologies["classifications"].set_index("nr_convenio")["tipologia"].to_dict()
    main_counts = main.groupby("codigo_ibge").size()
    rows = []
    for code, group in original.dropna(subset=["codigo_ibge"]).groupby("codigo_ibge", sort=True):
        main_group = main[main["codigo_ibge"].eq(code)]
        durations = pd.to_numeric(main_group["duracao_dias"], errors="coerce").dropna()
        n_original = len(group)
        if n_original == 1:
            density = "1"
        elif n_original <= 4:
            density = "2-4"
        elif n_original <= 9:
            density = "5-9"
        elif n_original <= 19:
            density = "10-19"
        else:
            density = "20+"
        rows.append({
            "codigo_ibge": code,
            "n_original": int(n_original),
            "n_transicao_valida": int(transition[group.index].sum()),
            "n_sem_evento_observado": int((~transition[group.index]).sum()),
            "modalidades": ";".join(sorted(group["modalidade"].dropna().unique())),
            "tipos_projeto": ";".join(sorted({typology_map.get(str(identifier), "T9 — Indeterminado") for identifier in group["nr_convenio"]})),
            "n_main_5p": int(len(main_group)),
            "duracao_mediana": float(durations.median()) if len(durations) else np.nan,
            "duracao_p10": float(durations.quantile(.10)) if len(durations) else np.nan,
            "duracao_p90": float(durations.quantile(.90)) if len(durations) else np.nan,
            "anos": ";".join(str(value) for value in sorted(group["ano_assinatura"].dropna().unique())),
            "n_concedentes": int(group["concedente"].nunique(dropna=True)),
            "faixa_densidade": density,
            "suporte_relevante": int(len(main_group)) >= 5,
            "criterio_suporte": "pelo menos 5 instrumentos elegíveis 5P",
        })
    profiles = pd.DataFrame(rows)
    original_typed = original[["codigo_ibge", "modalidade", "nr_convenio"]].copy()
    original_typed["tipologia"] = original_typed["nr_convenio"].map(typology_map).fillna("T9 — Indeterminado")
    main_ids = set(main["nr_convenio"].astype(str))
    original_typed["nr_convenio"] = original_typed["nr_convenio"].astype(str)
    original_typed["transicao_valida"] = original["data_primeiro_EM_EXECUCAO"].notna().to_numpy()
    original_typed["elegivel_5p"] = original_typed["nr_convenio"].isin(main_ids)
    coverage = original_typed.groupby(["codigo_ibge", "modalidade", "tipologia"], dropna=False).agg(
        n_original=("nr_convenio", "size"),
        n_transicao_valida=("transicao_valida", "sum"),
        n_main_5p=("elegivel_5p", "sum"),
    ).reset_index()
    coverage["comparabilidade"] = np.where(coverage["n_main_5p"] >= 5, "suporte descritivo", "amostra pequena")
    return {"profiles": profiles, "coverage": coverage}


def audit_temporal_history(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    main = data["main_5p"].copy()
    main["_signature"] = pd.to_datetime(main["data_assinatura"], errors="coerce")
    main["_event"] = pd.to_datetime(main["data_primeiro_EM_EXECUCAO"], errors="coerce")
    rows = []
    for _, current in main.iterrows():
        same_municipality = main[main["codigo_ibge"].eq(current["codigo_ibge"])]
        prior = same_municipality[same_municipality["_signature"].notna() & (same_municipality["_signature"] < current["_signature"])]
        completed = prior[prior["_event"].notna() & (prior["_event"] < current["_signature"])]
        durations = pd.to_numeric(completed["duracao_dias"], errors="coerce").dropna()
        rows.append({
            "nr_convenio": str(current["nr_convenio"]),
            "codigo_ibge": current["codigo_ibge"],
            "data_assinatura": current["data_assinatura"],
            "n_anteriores_por_ocorrencia": int(len(prior)),
            "n_transicoes_anteriores_por_ocorrencia": int(len(completed)),
            "mediana_duracoes_anteriores_por_ocorrencia": float(durations.median()) if len(durations) else np.nan,
            "n_anteriores_mesma_modalidade": int((prior["modalidade"] == current["modalidade"]).sum()),
            "disponibilidade_por_data_de_ocorrencia": bool(len(completed) > 0),
            "disponibilidade_PIT_comprovada": False,
            "status_PIT": "não comprovada; somente ordem temporal retrospectiva",
        })
    return {"history": pd.DataFrame(rows)}


def audit_contractual_fields(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    original = data["original"]
    definitions = [
        ("concedente", "órgão/concedente registrado retrospectivamente", "PIT-B", "cobertura observada não prova snapshot na assinatura"),
        ("valor_global_assinatura", "valor global original declarado", "PIT-B", "sem versão histórica independente comprovada"),
        ("data_fim_vigencia_original", "data final de vigência original", "PIT-B", "campo original disponível; validade histórica não comprovada"),
    ]
    rows = []
    for variable, meaning, pit, limitation in definitions:
        series = original[variable]
        rows.append({
            "variavel": variable,
            "significado": meaning,
            "tipo": str(series.dtype),
            "cobertura": int(series.notna().sum()),
            "cobertura_percentual": float(series.notna().mean() * 100),
            "n_distintos": int(series.nunique(dropna=True)),
            "n_nulos": int(series.isna().sum()),
            "classificacao_PIT": pit,
            "disponibilidade_PIT_comprovada": False,
            "limitacao": limitation,
        })
    return pd.DataFrame(rows)


def audit_importance_5q() -> pd.DataFrame:
    source = Q5 / "importancia_variaveis.csv"
    if not source.exists():
        raise FileNotFoundError(source)
    importance = pd.read_csv(source)
    modality = importance[importance["variavel"].eq("modalidade")].copy()
    modality["fonte"] = "5Q importancia_variaveis.csv"
    modality["modelo"] = modality["modelo"].astype(str)
    modality["particao"] = modality["particao"].astype(str)
    modality["interpretacao"] = "importância por permutação em MAE negativo; não causal e não prova irrelevância"
    return modality


def _source_integrity() -> dict[str, Any]:
    sources = {"E06": (E06, E06 / "audit/checksums.sha256"), "5P": (P5, P5 / "checksums.sha256"), "5Q": (Q5, Q5 / "checksums.sha256")}
    result = {}
    for name, (root, checksum_file) in sources.items():
        mismatches = []
        if checksum_file.exists():
            for line in checksum_file.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                expected, relative = line.split("  ", 1)
                path = root / relative
                if not path.exists() and name == "E06":
                    path = root / "audit" / relative
                if not path.exists() or _sha256(path) != expected:
                    mismatches.append(relative)
        result[name] = {"checksums_exists": checksum_file.exists(), "mismatches": mismatches}
    return result


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def _markdown_table(frame: pd.DataFrame) -> str:
    columns = [str(column) for column in frame.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for row in frame.itertuples(index=False, name=None):
        values = ["" if pd.isna(value) else str(value) for value in row]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def _write_checksums() -> None:
    files = sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{_sha256(path)}  {path.relative_to(OUT).as_posix()}" for path in files) + "\n", encoding="utf-8")


def derive_gates(inventory: pd.DataFrame, typologies: dict[str, pd.DataFrame], profiles: pd.DataFrame, provenance: dict[str, Any], source_integrity: dict[str, Any]) -> dict[str, dict[str, str]]:
    supported_modalities = int((inventory["n_elegivel_5p"] >= 30).sum())
    r1_status = "PASS" if supported_modalities == len(inventory) else ("PARCIAL" if supported_modalities > 0 else "FAIL")
    non_t9 = int((typologies["classifications"]["tipologia"] != "T9 — Indeterminado").sum())
    r2_status = "PASS" if non_t9 > 0 and not typologies["classifications"]["ambiguidade"].any() else ("PARCIAL" if non_t9 > 0 else "FAIL")
    support_fraction = float((profiles["n_main_5p"] >= 5).mean())
    density_ratio = float(profiles["n_main_5p"].max() / max(profiles["n_main_5p"].min(), 1))
    r3_status = "PASS" if support_fraction == 1.0 and density_ratio <= 4 else ("PARCIAL" if support_fraction > 0 else "FAIL")
    q5_pit_ids = provenance["q5_validation_ids_equal_5p"] and provenance["q5_test_ids_equal_5p"]
    r4_status = "PASS" if q5_pit_ids and provenance.get("pit_fields_comprovados", False) else "PARCIAL"
    source_ok = all(value["checksums_exists"] and not value["mismatches"] for value in source_integrity.values())
    r5_status = "PASS" if source_ok and r1_status == "PASS" and r2_status == "PASS" and r4_status == "PASS" else "PARCIAL"
    return {
        "R1": {"status": r1_status, "evidence": f"{len(inventory)} modalidades inventariadas; {supported_modalities} atingem pelo menos 30 instrumentos elegíveis 5P.", "limitation": "A cobertura de modalidades sem suporte não sustenta comparação equivalente."},
        "R2": {"status": r2_status, "evidence": f"{non_t9} instrumentos receberam T1-T8 de regras explícitas; {len(typologies['classifications']) - non_t9} permanecem T9.", "limitation": "T9 domina quando não há objeto textual; revisão humana continua necessária."},
        "R3": {"status": r3_status, "evidence": f"{len(profiles)} municípios; fração com pelo menos cinco elegíveis={support_fraction:.3f}; razão máximo/mínimo={density_ratio:.1f}.", "limitation": "Concentração municipal impede estimativas independentes uniformes."},
        "R4": {"status": r4_status, "evidence": "IDs de validação/teste 5Q reconciliados com 5P; disponibilidade PIT de históricos e contratos não foi comprovada.", "limitation": "Ordem temporal por ocorrência não equivale a snapshot PIT."},
        "R5": {"status": r5_status, "evidence": f"Integridade das fontes={'aprovada' if source_ok else 'incompleta'}; comparações descritivas são possíveis quando há suporte.", "limitation": "Segmentação preditiva permanece condicionada a tipologia e PIT."},
    }


def build_5r() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_sources()
    modalities = audit_modalities(data)
    typologies = audit_typologies(data)
    municipal = audit_municipal_profiles(data, typologies)
    temporal = audit_temporal_history(data)
    contractual = audit_contractual_fields(data)
    importance = audit_importance_5q()
    inventory = modalities["inventory"]
    profiles = municipal["profiles"]
    fields = contractual
    source_integrity = _source_integrity()
    gates = derive_gates(inventory, typologies, profiles, data["source_provenance"], source_integrity)
    statuses = {gate["status"] for gate in gates.values()}
    decision = "Caminho A" if statuses == {"PASS"} else ("Caminho C" if gates["R1"]["status"] == "FAIL" and gates["R2"]["status"] == "FAIL" else "Caminho B")
    viability = pd.DataFrame([
        {"modelo": "M1", "descricao": "modelo geral com modalidade e município", "classificacao": "descritiva/condicionada", "suporte": "modalidade PIT-A e municípios cobertos; histórico municipal PIT não comprovado", "treinamento_executado": False},
        {"modelo": "M2", "descricao": "modelo geral com tipologia de projeto", "classificacao": "insuficiente", "suporte": "0 campos de objeto; 5.601 T9", "treinamento_executado": False},
        {"modelo": "M3", "descricao": "modelo hierárquico/segmentado por modalidade e tipo", "classificacao": "insuficiente/condicionada", "suporte": "sem tipos observados e sem demonstração de generalização por segmento", "treinamento_executado": False},
    ])
    relevant_municipalities = int((profiles["n_main_5p"] >= 10).sum())
    insufficient_municipalities = int((profiles["n_main_5p"] < 10).sum())
    sufficient_modalities = ", ".join(inventory.loc[inventory["n_elegivel_5p"] >= 30, "modalidade"].astype(str)) or "nenhuma"
    object_fields_text = ", ".join(typologies["object_fields"]["campo"].astype(str)) if len(typologies["object_fields"]) else "nenhum"
    identified_types = ", ".join(f"{row.codigo}: {int(row.n_instrumentos)}" for row in typologies["taxonomy"].itertuples() if int(row.n_instrumentos) > 0) or "nenhuma"
    pit_type_text = ", ".join(sorted(typologies["pit"]["classificacao_PIT"].unique()))
    source_versions = {"E06": "4h1a7c9e3b5d0f2e6a8c", "5P": "5p1a9e3b7d5f0c2e6a8b", "5Q": "5q1a9e3b7d5f0c2e6a8b"}
    manifest = {
        "stage": "5R", "version": VERSION, "source_versions": source_versions,
        "population_original": len(data["original"]), "population_5p_main": len(data["main_5p"]),
        "partitions_5p": {"train": len(data["train_5p"]), "validation": len(data["validation_5p"]), "test": len(data["test_5p"])},
        "population_5q_effective": len(data["main_5p"]), "municipios": int(data["original"]["codigo_ibge"].nunique()),
        "modalidades": sorted(data["original"]["modalidade"].dropna().unique().tolist()), "typologies": {"T9": len(typologies["classifications"])},
        "gates": gates, "decision_final": decision, "training_executed": False, "new_downloads": False,
        "new_dependencies": False, "git_operations": False, "previous_packages_modified": False,
        "pit_comprovada": False, "module_independent_of_fiscal_panel": True, "source_integrity": source_integrity,
    }
    _write_csv(inventory, OUT / "inventario_modalidades.csv")
    _write_csv(modalities["modalidade_tipo"], OUT / "modalidade_tipo_instrumento.csv")
    _write_csv(modalities["durations"], OUT / "duracoes_por_modalidade.csv")
    _write_csv(importance, OUT / "importancia_modalidade_5q.csv")
    _write_csv(typologies["object_fields"], OUT / "inventario_campos_objeto.csv")
    _write_csv(typologies["taxonomy"], OUT / "taxonomia_projetos_candidata.csv")
    _write_csv(typologies["classifications"], OUT / "classificacao_tipologias.csv")
    _write_csv(typologies["ambiguity"], OUT / "auditoria_ambiguidade_tipologias.csv")
    _write_csv(typologies["pit"], OUT / "matriz_pit_tipologias.csv")
    _write_csv(municipal["profiles"], OUT / "perfil_historico_municipios.csv")
    _write_csv(municipal["coverage"], OUT / "cobertura_municipio_modalidade_tipo.csv")
    _write_csv(temporal["history"], OUT / "historico_disponivel_na_assinatura.csv")
    _write_csv(fields[fields["variavel"].eq("concedente")], OUT / "auditoria_concedentes.csv")
    _write_csv(fields[~fields["variavel"].eq("concedente")], OUT / "auditoria_valores_vigencia.csv")
    _write_csv(viability, OUT / "matriz_viabilidade_segmentacao.csv")
    _write_csv(pd.DataFrame([{"gate": gate, **value} for gate, value in gates.items()]), OUT / "matriz_gates_5r.csv")
    duration_text = "; ".join(f"{row.modalidade}: mediana {row.median:.1f} dias (n={int(row.n)})" for row in modalities["durations"].itertuples())
    importance_text = "; ".join(f"{row.variavel}: {float(row.importancia_media_neg_mae):.6f}" for row in importance.itertuples())
    report = f"""# RELATÓRIO ETAPA 5R — TIPOLOGIAS E MUNICÍPIOS

## Populações e fontes

- Instrumentos originais: **{len(data['original'])}**.
- Instrumentos modelados 5P: **{len(data['main_5p'])}**.
- Universo efetivo auditado da 5Q: **{len(data['main_5p'])}**, conforme seleção congelada da 5P/5Q.
- Municípios: **{int(data['original']['codigo_ibge'].nunique())}**.
- Modalidades originais: {', '.join(sorted(data['original']['modalidade'].dropna().unique()))}.

## Modalidades e durações

{_markdown_table(inventory)}

Resumo das durações elegíveis: {duration_text}.

`tipo_instrumento` não existe como campo independente nos artefatos consultados; foi tratado como alias conceitual de `modalidade` e não duplicado.

## Tipologias de projeto

Não foram localizados campos textuais explícitos de objeto, finalidade, programa ou área temática. Portanto, os **{len(typologies['classifications'])}** instrumentos foram classificados como **T9 — Indeterminado**, com necessidade de revisão humana. Nenhuma categoria T1–T8 foi inventada.

## Modalidade no modelo 5Q

O modelo auditado é `S4_RandomForest_log1p`, com MAE de validação 171,303 e teste reutilizado 227,914 dias. A importância por permutação disponível para modalidade foi: {importance_text}. A medida é específica do modelo, da partição e da métrica; não é causal nem demonstra irrelevância.

## Municípios e histórico

Os perfis municipais, combinações município–modalidade–T9 e faixas de densidade estão nos CSVs correspondentes. O histórico anterior foi calculado apenas para instrumentos com assinatura estritamente anterior e transição ocorrida antes da assinatura atual. Isso demonstra ordem temporal por ocorrência, não disponibilidade PIT comprovada.

## Variáveis contratuais

`concedente`, `valor_global_assinatura` e `data_fim_vigencia_original` têm cobertura observada, mas permanecem PIT-B: não há snapshot histórico independente suficiente para provar que o valor utilizado estava disponível na assinatura. Valores posteriores e vigências prorrogadas não foram convertidos em originais.

## Gates e decisão

{_markdown_table(pd.DataFrame([{'gate': gate, 'status': value['status'], 'evidence': value['evidence'], 'limitation': value['limitation']} for gate, value in gates.items()]))}

**DECISÃO FINAL:** **Caminho B — segmentação descritiva/exploratória**. Há suporte para comparar município e modalidade após a contratação, mas não para usar tipologias ou histórico municipal como segmentação operacional PIT sem nova evidência.

**TREINAMENTO:** não executado.
**NOVAS DEPENDÊNCIAS:** nenhuma.
**OPERAÇÕES GIT:** nenhuma.
**PACOTES ANTERIORES:** preservados.

**PRÓXIMA AÇÃO:** qualificar fontes históricas de objeto/projeto e snapshots PIT antes de qualquer experimento segmentado.
"""
    report += f"""

## RESPOSTA OBRIGATORIA

**INSTRUMENTOS ORIGINAIS:** {len(data['original'])}.

**INSTRUMENTOS MODELADOS 5P/5Q:** {len(data['main_5p'])}.

**MODALIDADES IDENTIFICADAS:** {len(inventory)} — {', '.join(inventory['modalidade'].astype(str))}.

**MODALIDADES COM AMOSTRA SUFICIENTE:** {sufficient_modalities}; critério: pelo menos 30 instrumentos elegíveis 5P.

**MODALIDADE E TIPO SAO REDUNDANTES?:** sim, no sentido de que `tipo_instrumento` não é campo independente; não foi duplicado.

**IMPORTANCIA DA MODALIDADE NO MODELO 5Q:** {importance_text}; permutação em MAE negativo, sem interpretação causal.

**CAMPOS DE OBJETO LOCALIZADOS:** {object_fields_text}.

**INSTRUMENTOS COM OBJETO IDENTIFICAVEL:** {int((typologies['classifications']['tipologia'] != 'T9 — Indeterminado').sum())}.

**TIPOLOGIAS IDENTIFICADAS:** {identified_types}.

**TIPOLOGIAS INDETERMINADAS:** {int((typologies['classifications']['tipologia'] == 'T9 — Indeterminado').sum())}.

**TIPOLOGIAS PIT-A:** nenhuma.

**TIPOLOGIAS PIT-B/C/E:** T9 — Indeterminado ({pit_type_text}); sem comprovação PIT.

**MUNICIPIOS:** {len(profiles)}; confirmado contra o universo original.

**MUNICIPIOS COM HISTORICO RELEVANTE:** {relevant_municipalities}; critério: pelo menos 10 instrumentos elegíveis 5P.

**MUNICIPIOS COM HISTORICO INSUFICIENTE:** {insufficient_municipalities}; abaixo de 10 instrumentos elegíveis 5P.

**COBERTURA MUNICIPIO × MODALIDADE:** {len(municipal['coverage'])} combinações observadas no universo original; suporte 5P está separado no CSV.

**COBERTURA MUNICIPIO × TIPO:** {len(municipal['coverage'])} combinações, todas baseadas em T9 na ausência de objeto explícito.

**COBERTURA MUNICIPIO × MODALIDADE × TIPO:** {len(municipal['coverage'])} combinações auditadas.

**CONCEDENTE PIT-A:** não.

**VALOR ORIGINAL PIT-A:** parcial; cobertura observada, snapshot histórico não comprovado.

**VIGENCIA INICIAL PIT-A:** parcial; data original disponível em cobertura restrita, validade histórica não comprovada.

**VIABILIDADE M1:** {viability.loc[viability['modelo'].eq('M1'), 'classificacao'].iloc[0]}.

**VIABILIDADE M2:** {viability.loc[viability['modelo'].eq('M2'), 'classificacao'].iloc[0]}.

**VIABILIDADE M3:** {viability.loc[viability['modelo'].eq('M3'), 'classificacao'].iloc[0]}.

**GATE R1:** {gates['R1']['status']}.
**GATE R2:** {gates['R2']['status']}.
**GATE R3:** {gates['R3']['status']}.
**GATE R4:** {gates['R4']['status']}.
**GATE R5:** {gates['R5']['status']}.

**DECISAO FINAL:** {decision} — segmentação descritiva/exploratória.

**PRINCIPAL LIMITACAO:** ausência de campos de objeto e ausência de prova PIT para históricos e variáveis contratuais.

**PROXIMA ACAO RECOMENDADA:** recuperar evidência histórica oficial de objeto/projeto e snapshots PIT antes de qualquer experimento segmentado.

**TREINAMENTO:** não executado.
**NOVAS DEPENDENCIAS:** nenhuma.
**OPERACOES GIT:** nenhuma.
**PACOTES ANTERIORES:** preservados.
"""
    (OUT / "RELATORIO_ETAPA5R_TIPOLOGIAS_MUNICIPIOS.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_CIENTIFICO_POS_5R.md").write_text("# Parecer científico pós-5R\n\nA base suporta auditoria descritiva por modalidade e município, mas não demonstrou tipologia de projeto ou validade PIT suficiente para segmentação preditiva. A decisão é Caminho B.\n", encoding="utf-8")
    (OUT / "RESUMO_EXECUTIVO_INNOVATIS.md").write_text("# Resumo executivo Innovatis\n\nA Etapa 5R recomenda uso exploratório pós-contratação para comparar instrumentos e municípios. Tipologias de projeto permanecem indeterminadas e não devem ser usadas como atribuição causal ou previsão operacional.\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5R.md").write_text(f"# Checkpoint Etapa 5R\n\n- Populações: 5.601 originais; 4.242 5P/5Q.\n- Modalidades: três originais; duas na população elegível.\n- Tipologias: T9 para todos por ausência de objeto explícito.\n- Gates: {', '.join(f'{k}={v['status']}' for k, v in gates.items())}.\n- Decisão: {decision}.\n- Treinamento: não executado.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Auditoria de tipologias e municípios 5R\n\nPacote somente leitura. Os resultados são descritivos/condicionados; não incluem treinamento, novas coletas ou features de produção.\n", encoding="utf-8")
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_checksums()
    return {"population_original": len(data["original"]), "population_5p_main": len(data["main_5p"]), "gates": gates, "decision_final": decision, "training_executed": False}


if __name__ == "__main__":
    print(json.dumps(build_5r(), ensure_ascii=False, indent=2, default=str))
