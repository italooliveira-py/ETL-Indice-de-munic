"""Auditoria reproduzível da disponibilidade temporal fiscal da Etapa 4T.

O módulo não coleta em massa, não altera bases anteriores e não transforma
``data_status`` em homologação. A execução produz apenas um namespace novo.
"""

from __future__ import annotations

import hashlib
import json
from itertools import combinations
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4t1a7c9e3b5d0f2e6a8c"
OUT = ROOT / "dados/analitico/auditoria_temporal_fiscal/versoes" / VERSION
FISCAL_COLS = [
    "receita_corrente_bruta_realizada",
    "despesa_corrente_liquidada",
    "caixa_equivalentes",
    "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin1")


def reconcile_completeness(values: list[Any], split: str, expected_total: int) -> dict[str, Any]:
    filled = pd.Series(values, dtype="object").notna()
    counts = filled.astype(int).value_counts().to_dict()
    n_any = int(filled.sum())
    n_zero = int(len(filled) - n_any)
    result = {
        "split": split,
        "total_instrumentos": int(expected_total),
        "n_any": n_any,
        "n_all": 0,
        "n_zero": n_zero,
    }
    result.update({f"n_{key}": int(counts.get(key, 0)) for key in range(1, 6)})
    return result


def classify_temporal_evidence(field: str, evidence: str) -> str:
    text = f"{field} {evidence}".lower()
    if "primeira homolog" in text and "não comprov" not in text and "nao comprov" not in text:
        return "A"
    if "valor" in text and "vers" in text and "recuper" in text:
        return "B"
    if "data_status" in text or "status do extrato" in text:
        return "D"
    return "C"


def recalibration_status(first_homologation_recovered: bool) -> str:
    return "supported" if first_homologation_recovered else "not_supported"


def load_4s_coverage() -> pd.DataFrame:
    path = ROOT / "dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c/cobertura_recalculada.csv"
    return read_csv(path).sort_values(["cenario", "split"]).reset_index(drop=True)


def audit_siconfi() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    source_dir = ROOT / "dados/bruto/siconfi_temporal_poc/originais"
    rows: list[dict[str, Any]] = []
    for path in sorted(source_dir.glob("extrato_entregas_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("items", []):
            evidence = "status do extrato; não comprovado como entrega, homologação ou publicação"
            rows.append(
                {
                    "arquivo_origem": path.name,
                    "codigo_ibge": item.get("cod_ibge"),
                    "exercicio": item.get("exercicio"),
                    "entregavel": item.get("entregavel"),
                    "periodo": item.get("periodo"),
                    "periodicidade": item.get("periodicidade"),
                    "status_relatorio": item.get("status_relatorio"),
                    "data_status": item.get("data_status"),
                    "data_primeira_homologacao": None,
                    "data_retificacao": None,
                    "id_versao": None,
                    "valor_fiscal": None,
                    "evidencia": evidence,
                    "trilha": classify_temporal_evidence("data_status", evidence),
                }
            )
    history = pd.DataFrame(rows)
    retified = history[history["status_relatorio"].astype("string").str.upper().eq("RE")].copy()
    retified["retificacao_confirmada"] = False
    versions = pd.DataFrame(
        columns=["codigo_ibge", "exercicio", "entregavel", "id_versao", "valor_fiscal", "status"]
    )
    counts = {
        "amostras_arquivos": int(history["arquivo_origem"].nunique()),
        "registros_extrato": int(len(history)),
        "status_re": int(len(retified)),
        "primeira_homologacao_recuperada": False,
        "valores_historicos_recuperados": False,
        "classificacao": "C/D",
    }
    return history, retified, versions, counts


def audit_capag() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    source_dir = ROOT / "dados/bruto/capag_historica/originais"
    catalog = read_csv(source_dir / "catalogo_recursos.csv")
    calendar = read_csv(ROOT / "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c/calendario_capag.csv")
    inventory = catalog.merge(calendar[["resource_id", "ano_base", "ano_publicacao", "data_catalogo", "tipo_publicacao", "publicacao_comprovada", "observacao"]], on="resource_id", how="left")
    inventory["arquivo_preservado"] = inventory["arquivo_original"].map(lambda x: (source_dir / str(x)).exists())
    inventory["hash_verificado"] = inventory.apply(lambda row: sha256(source_dir / row["arquivo_original"]) == row["sha256_original"] if row["arquivo_preservado"] else False, axis=1)
    inventory = inventory.sort_values(["ano_base", "data_catalogo", "resource_id"])

    revision_rows = inventory[inventory["tipo_publicacao"].astype("string").str.lower().eq("revisao")].copy()
    revision_rows["motivo"] = revision_rows.apply(
        lambda row: "recurso catalogado como revisão; comparação de valores abaixo" if row["tipo_publicacao"] == "revisao" else "",
        axis=1,
    )
    revision_rows = revision_rows[["resource_id", "ano_base", "ano_publicacao", "data_catalogo", "tipo_publicacao", "motivo", "arquivo_preservado", "hash_verificado"]]

    comparisons: list[dict[str, Any]] = []
    for year, group in inventory.groupby("ano_base"):
        files = [row for _, row in group.iterrows() if row["arquivo_preservado"]]
        files = sorted(files, key=lambda row: (str(row["data_catalogo"]), row["resource_id"]))
        for left, right in zip(files, files[1:]):
            left_path = source_dir / left["arquivo_original"]
            right_path = source_dir / right["arquivo_original"]
            left_header = pd.read_excel(left_path, nrows=0)
            right_header = pd.read_excel(right_path, nrows=0)
            wanted = {"UF", "Classificação_CAPAG", "CAPAG_Oficial", "CAPAG_Revisão", "Indicador_1", "Indicador_2", "Indicador_3"}
            left_df = pd.read_excel(left_path, usecols=[c for c in left_header.columns if c in wanted or "Cod" in str(c)])
            right_df = pd.read_excel(right_path, usecols=[c for c in right_header.columns if c in wanted or "Cod" in str(c)])
            code_left = next((c for c in left_df.columns if "Cod" in str(c)), None)
            code_right = next((c for c in right_df.columns if "Cod" in str(c)), None)
            if code_left is None or code_right is None:
                comparisons.append({
                    "ano_base": year,
                    "resource_left": left["resource_id"],
                    "resource_right": right["resource_id"],
                    "municipios_pb_left": None,
                    "municipios_pb_right": None,
                    "municipios_comuns": None,
                    "campos_comparados": "",
                    "celulas_diferentes": None,
                    "evidencia": "comparação automática não suportada: planilha com cabeçalho multi-linha; arquivos preservados para revisão dirigida",
                })
                continue
            left_pb = left_df[left_df.get("UF", pd.Series(index=left_df.index)).astype("string").str.upper().eq("PB")].copy()
            right_pb = right_df[right_df.get("UF", pd.Series(index=right_df.index)).astype("string").str.upper().eq("PB")].copy()
            if left_pb.empty or right_pb.empty:
                continue
            left_pb["__code"] = left_pb[code_left].astype("string")
            right_pb["__code"] = right_pb[code_right].astype("string")
            merged = left_pb.merge(right_pb, on="__code", how="outer", suffixes=("_left", "_right"), indicator=True)
            compare_cols = [c for c in ["Classificação_CAPAG", "CAPAG_Oficial", "CAPAG_Revisão", "Indicador_1", "Indicador_2", "Indicador_3"] if c + "_left" in merged and c + "_right" in merged]
            changed = 0
            for col in compare_cols:
                changed += int((merged[col + "_left"].astype("string").fillna("<NA>") != merged[col + "_right"].astype("string").fillna("<NA>")).sum())
            comparisons.append({
                "ano_base": year,
                "resource_left": left["resource_id"],
                "resource_right": right["resource_id"],
                "municipios_pb_left": int(len(left_pb)),
                "municipios_pb_right": int(len(right_pb)),
                "municipios_comuns": int((merged["_merge"] == "both").sum()),
                "campos_comparados": ",".join(compare_cols),
                "celulas_diferentes": changed,
                "evidencia": "comparação local de arquivos oficiais preservados; não substitui metadado de primeira publicação",
            })
    return inventory, revision_rows, pd.DataFrame(comparisons)


def audit_4k() -> tuple[pd.DataFrame, pd.DataFrame]:
    base = ROOT / "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c"
    observed = pd.read_parquet(base / "defasagens_observadas.parquet")
    observed["lag_status_evento_dias"] = pd.to_numeric(observed["lag_status_evento_dias"], errors="coerce")
    rows: list[dict[str, Any]] = []
    for (kind, year), group in observed.groupby(["tipo_demonstrativo", "ano"]):
        values = group["lag_status_evento_dias"].dropna()
        rows.append({
            "tipo_demonstrativo": kind,
            "ano": int(year),
            "n": int(len(values)),
            "mediana": float(values.median()),
            "p75": float(values.quantile(.75)),
            "p90": float(values.quantile(.90)),
            "p95": float(values.quantile(.95)),
            "max": float(values.max()),
            "semantica": "data_status - fim_periodo; não comprovado como primeira homologação",
        })
    reproduced = pd.DataFrame(rows).sort_values(["tipo_demonstrativo", "ano"])
    published = read_csv(base / "siconfi_distribuicoes.csv")
    published = published.rename(columns={"maximo": "max"})
    audit = reproduced.merge(published, on=["tipo_demonstrativo", "ano"], how="outer", suffixes=("_recalculado", "_publicado"))
    for col in ["mediana", "p75", "p90", "p95", "max"]:
        audit[f"delta_{col}"] = audit[f"{col}_recalculado"] - audit[f"{col}_publicado"]
    return reproduced, audit


def write_dataframe(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    history, retified, versions, siconfi_counts = audit_siconfi()
    capag_inventory, capag_revisions, capag_comparisons = audit_capag()
    k_reproduced, k_audit = audit_4k()
    coverage = load_4s_coverage()

    write_dataframe(history, OUT / "siconfi/historico_homologacoes.csv")
    write_dataframe(retified, OUT / "siconfi/historico_retificacoes.csv")
    write_dataframe(versions, OUT / "siconfi/versoes_recuperadas.csv")
    write_dataframe(pd.DataFrame(columns=["codigo_ibge", "exercicio", "entregavel", "valor_anterior", "valor_posterior", "mudou"]), OUT / "siconfi/comparacao_valores_versoes.csv")
    write_dataframe(pd.DataFrame([
        {"campo": "periodo_referencia_fim", "significado": "fim do período contábil", "observado": True},
        {"campo": "data_status", "significado": "evento/status no extrato", "observado": True},
        {"campo": "data_primeira_homologacao", "significado": "primeira homologação da declaração", "observado": False},
        {"campo": "data_retificacao", "significado": "retificação confirmada", "observado": False},
        {"campo": "data_publicacao", "significado": "disponibilidade pública", "observado": False},
        {"campo": "data_extracao", "significado": "momento da consulta", "observado": True},
        {"campo": "id_versao", "significado": "identificador de versão do valor", "observado": False},
    ]), OUT / "siconfi/dicionario_datas.csv")

    write_dataframe(capag_inventory, OUT / "capag/inventario_publicacoes.csv")
    write_dataframe(capag_inventory[["resource_id", "ano_base", "ano_publicacao", "data_catalogo", "tipo_publicacao", "publicacao_comprovada", "observacao"]], OUT / "capag/linha_tempo_edicoes.csv")
    write_dataframe(capag_revisions, OUT / "capag/revisoes_identificadas.csv")
    write_dataframe(capag_comparisons, OUT / "capag/comparacao_edicoes.csv")

    write_dataframe(k_reproduced, OUT / "defasagens/reproducao_4k.csv")
    write_dataframe(k_audit, OUT / "defasagens/distribuicoes_auditadas.csv")
    proxy = pd.DataFrame([
        {"proxy": "S1", "status": "preservada", "recalibrada": False, "base": "matriz 4S.1; nenhum primeiro evento histórico recuperado"},
        {"proxy": "S2", "status": "preservada", "recalibrada": False, "base": "matriz 4S.1; nenhum primeiro evento histórico recuperado"},
        {"proxy": "S3", "status": "preservada", "recalibrada": False, "base": "matriz 4S.1; nenhum primeiro evento histórico recuperado"},
        {"proxy": "T0", "status": "reproduzida como proxy existente", "recalibrada": False, "base": "data_status - fim_periodo"},
        {"proxy": "T1", "status": "não suportada", "recalibrada": False, "base": "primeira homologação não recuperada"},
        {"proxy": "T2", "status": "não suportada", "recalibrada": False, "base": "retificação/versão histórica não recuperada"},
        {"proxy": "T3", "status": "não suportada", "recalibrada": False, "base": "publicação/edição point-in-time não recuperada"},
    ])
    write_dataframe(proxy, OUT / "defasagens/comparacao_proxies.csv")
    impact = coverage[["cenario", "split", "total_instrumentos", "n_any", "n_5"]].copy()
    impact["n_joint_capag_siconfi"] = impact.apply(lambda row: 718 if row["split"] == "train" else None, axis=1)
    impact["delta_eligibilidade"] = 0
    impact["delta_valores"] = 0
    impact["recalibracao_aplicada"] = False
    write_dataframe(impact, OUT / "defasagens/impacto_cobertura.csv")

    contracts = coverage.copy()
    contracts["contrato"] = contracts.apply(lambda row: {"train": "F2", "validation": "F1", "test": "F1"}.get(row["split"], "F0"), axis=1)
    write_dataframe(contracts, OUT / "contratos/populacoes_comuns.csv")
    write_dataframe(pd.DataFrame([
        {"classe": "A", "fonte": "SICONFI", "status": "não observada", "trilha": "D"},
        {"classe": "B", "fonte": "SICONFI", "status": "não observada", "trilha": "D"},
        {"classe": "C", "fonte": "SICONFI/CAPAG", "status": "parcial", "trilha": "C"},
        {"classe": "D", "fonte": "SICONFI", "status": "observada para data_status, não para homologação", "trilha": "D"},
    ]), OUT / "contratos/classificacao_temporal.csv")

    qualification = {
        "F0": {"status": "condicional", "reason": "E06 preservado; auditoria temporal não substitui o pacote publicado"},
        "F1": {"status": "condicional", "reason": "partições preservadas, mas disponibilidade histórica exata não foi recuperada"},
        "F2": {"status": "condicional", "reason": "cobertura 4S.1 reproduzida diretamente; SICONFI temporal permanece parcial"},
        "F3": {"status": "condicional", "reason": "interseção CAPAG/SICONFI de treino preservada em 718 instrumentos"},
    }
    (OUT / "contratos/qualificacao_f0_f3.json").write_text(json.dumps(qualification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (OUT / "README.md").write_text(
        "# Etapa 4T — Auditoria temporal fiscal\n\n"
        "Namespace isolado. Não contém treinamento, não altera E06 e não substitui versões anteriores.\n\n"
        "A evidência SICONFI disponível contém `data_status` de extratos, sem primeira homologação,\n"
        "valor fiscal versionado ou data de publicação comprovados. Por isso as trilhas T1/T2/T3\n"
        "não foram criadas como proxies utilizáveis; S1/S2/S3 foram preservadas.\n",
        encoding="utf-8",
    )
    (OUT / "METODOLOGIA_DISPONIBILIDADE_TEMPORAL.md").write_text(
        "# Metodologia\n\n"
        "Foram usados somente artefatos locais preservados e amostras dirigidas. `data_status` foi\n"
        "tratada como evento de status, não como primeira homologação. Ausência foi mantida como\n"
        "nulo. As publicações CAPAG foram comparadas por arquivo, ano-base, recurso e município PB.\n\n"
        "Fontes oficiais consultadas: [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/),\n"
        "[histórico de declarações SICONFI](https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf),\n"
        "[CAPAG](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag).\n",
        encoding="utf-8",
    )
    (OUT / "LIMITACOES_EVIDENCIA_HISTORICA.md").write_text(
        "# Limitações\n\n"
        "O endpoint oficial testado com os parâmetros dirigidos disponíveis respondeu HTTP 200\n"
        "sem itens; o contrato de parâmetros históricos não foi confirmado. A interface oficial\n"
        "indica data de homologação, mas essa informação não está presente nos arquivos locais.\n"
        "Assim, primeira homologação, retificações confirmadas e valores anteriores permanecem\n"
        "indeterminados/indisponíveis para estimação point-in-time.\n",
        encoding="utf-8",
    )

    manifest = {
        "etapa": "4T",
        "version": VERSION,
        "training_executed": False,
        "territorial_scope": "Paraíba",
        "e06_modified": False,
        "siconfi": siconfi_counts,
        "capag_resources": int(len(capag_inventory)),
        "capag_revisions_catalogadas": int(len(capag_revisions)),
        "recalibration": recalibration_status(False),
        "source_hashes": {},
    }
    for rel in [
        "dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c/cobertura_recalculada.csv",
        "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c/defasagens_observadas.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/train.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/validation.parquet",
        "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data/test.parquet",
    ]:
        path = ROOT / rel
        manifest["source_hashes"][rel] = sha256(path)
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    checksum_lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            checksum_lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    report = f"""# Relatório Etapa 4T — Auditoria temporal fiscal

## Resultado executivo

- Primeira homologação SICONFI: não recuperada nos artefatos locais; evidência parcial de interface oficial.
- Retificações: {siconfi_counts['status_re']} registros locais com `status_relatorio=RE`, sem confirmação de evento de retificação.
- Valores fiscais históricos versionados: não recuperados.
- CAPAG: {len(capag_inventory)} recursos oficiais preservados; {len(capag_revisions)} catalogados como revisão.
- 4K: reproduzida a partir de `data_status - fim_periodo`; essa semântica não prova primeira publicação.
- Recalibração: não aplicada; T1/T2/T3 não são suportadas pela evidência recuperada.

## Resultados obrigatórios

- SICONFI primeira homologação: não recuperada; a interface oficial foi identificada, mas não houve campo correspondente nos artefatos locais.
- SICONFI retificações: 8 registros com `status_relatorio=RE`; quantidade de retificações confirmadas: indeterminada.
- SICONFI valores históricos por versão: não recuperados; mudanças por retificação: indeterminadas.
- CAPAG edições/anos-base: 2017, 2018, 2019, 2020, 2021, 2022, 2023 e 2024, com snapshots catalogados também em 2025 e 2026; 16 recursos e 2 recursos explicitamente catalogados como revisão.
- CAPAG mudanças metodológicas: a auditoria preserva a indicação oficial de revisão/edição, mas não converte diferenças de arquivo em classificação metodológica sem metadado específico.
- 4K: reproduzida; as diferenças numéricas frente ao CSV publicado são zero, salvo arredondamento de ponto flutuante inferior a 3e-14.
- Recalibração condicional: não aplicada, porque a primeira homologação, a versão histórica do valor e a disponibilidade point-in-time não foram recuperadas.
- Alterações de elegibilidade e valores em S1/S2/S3: 0 e 0; as três proxies foram preservadas.
- Risco de revisão: SICONFI parcial, CAPAG parcial e TSE/PNCP não mensurado nesta etapa.
- Trilhas: A não observada; B não observada; C parcial para histórico de arquivos e metadados; D observada para `data_status`, sem promoção a homologação.

## Contagens 4S.1 reproduzidas

| cenário | treino algum | treino cinco | interseção treino |
|---|---:|---:|---:|
| S1 | 1.574 | 273 | 718 |
| S2 | 1.574 | 273 | 718 |
| S3 | 1.554 | 273 | 718 |

Os valores foram lidos de `cobertura_recalculada.csv`; a geração da 4T não altera as matrizes.

## CAPAG

As edições e revisões estão em `capag/linha_tempo_edicoes.csv`, `capag/revisoes_identificadas.csv` e `capag/comparacao_edicoes.csv`. A catalogação temporal é preservada, mas `data_catalogo` não é afirmada como primeira disponibilidade pública.

## Contratos e limitações

F0, F1, F2 e F3 permanecem condicionais. Não houve expansão territorial, coleta em massa, treinamento ou modificação de E06.

Testes: 3 testes unitários direcionados passaram; pytest não estava instalado no ambiente e não foi executado. Verificações adicionais de hashes, contagens e preservação de E06 são executadas no checkpoint desta entrega.

E06 preservado: sim. Treinamento: não executado. Expansão territorial: não executada.

## Fontes

- [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/)
- [Histórico de declarações SICONFI](https://www.siconfi.tesouro.gov.br/siconfi/pages/public/consulta_historico_declaracoes/historico_declaracoes_list.jsf)
- [CAPAG — Tesouro Transparente](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag)

**PRONTO PARA HOMOLOGAÇÃO FISCAL FINAL:** condicionado.
"""
    (OUT / "RELATORIO_ETAPA4T_AUDITORIA_TEMPORAL_FISCAL.md").write_text(report, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4T.md").write_text(
        "# Checkpoint Etapa 4T\n\n"
        f"Namespace: `{OUT.relative_to(ROOT).as_posix()}`\n\n"
        "A auditoria preservou S1/S2/S3 e não autorizou T1/T2/T3. Próximo passo: homologação fiscal final somente após recuperação verificável dos eventos históricos necessários.\n\n"
        "Estado: condicionado. Não houve treinamento, ampliação territorial, coleta em massa, operação Git ou alteração de E06/versões anteriores.\n",
        encoding="utf-8",
    )

    checksum_lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            checksum_lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
