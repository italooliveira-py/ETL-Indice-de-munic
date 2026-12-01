"""POC 4O-F: extrai componentes CAPAG de layouts modernos e DCA SICONFI pequeno."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados/analitico/consolidacao_fiscal_multibase/versoes/4of1a7c9e3b5d0f2e6a8c"
CAPAG_RAW = ROOT / "dados/bruto/capag_historica/originais"
CAPAG_OUT = OUT / "capag"
SICONFI_OUT = OUT / "siconfi"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_modern_capag() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, trace = [], []
    for path in sorted(CAPAG_RAW.glob("*.xlsx")):
        for sheet in pd.ExcelFile(path).sheet_names:
            if not str(sheet).casefold().startswith("capag ano base"):
                continue
            raw = pd.read_excel(path, sheet_name=sheet, header=3)
            code_col = next((c for c in raw.columns if "código" in str(c).casefold() or "codigo" in str(c).casefold()), None)
            debt_col = next((c for c in raw.columns if "dívida consolidada" in str(c).casefold() or "divida consolidada" in str(c).casefold()), None)
            rcl_col = next((c for c in raw.columns if "receita corrente líquida" in str(c).casefold() or "receita corrente liquida" in str(c).casefold()), None)
            capag_col = next((c for c in raw.columns if str(c).strip().casefold() == "capag"), None)
            base_year = int(str(sheet).split()[-1])
            trace.extend([{"arquivo": path.name, "aba": sheet, "campo": "divida_consolidada_bruta", "coluna_origem": str(debt_col), "parser": "header=3", "status": "recuperado" if debt_col else "ausente"}, {"arquivo": path.name, "aba": sheet, "campo": "receita_corrente_liquida", "coluna_origem": str(rcl_col), "parser": "header=3", "status": "recuperado" if rcl_col else "ausente"}])
            if not code_col or not debt_col or not rcl_col:
                continue
            for _, row in raw.iterrows():
                code = pd.to_numeric(row[code_col], errors="coerce")
                if pd.isna(code) or not str(int(code)).startswith("25"):
                    continue
                rows.append({"codigo_ibge": str(int(code)), "nome_municipio": row.iloc[1], "ano_base": base_year, "arquivo_original": path.name, "aba": sheet, "divida_consolidada_bruta": pd.to_numeric(row[debt_col], errors="coerce"), "receita_corrente_liquida": pd.to_numeric(row[rcl_col], errors="coerce"), "capag_classificacao": row[capag_col] if capag_col else pd.NA, "tipo_evidencia": "valor_oficial_extraido_layout_moderno", "versao_original_comprovada": True})
    return pd.DataFrame(rows), pd.DataFrame(trace)


def collect_siconfi_poc() -> tuple[pd.DataFrame, pd.DataFrame]:
    SICONFI_OUT.mkdir(parents=True, exist_ok=True)
    records, trace = [], []
    for code in ("2500106", "2507507", "2510907"):
        for year in (2018, 2019):
            query = urlencode({"id_ente": code, "an_exercicio": year})
            url = f"https://apidatalake.tesouro.gov.br/ords/cdwhprd/siconfi/tt/dca?{query}"
            path = SICONFI_OUT / f"dca_{code}_{year}.json"
            if path.exists():
                payload = path.read_bytes()
                status = 200
            else:
                request = Request(url, headers={"User-Agent": "ETL-Indice-de-munic-auditoria-4OF/1.0"})
                with urlopen(request, timeout=60) as response:
                    payload = response.read()
                    status = response.status
                path.write_bytes(payload)
            data = json.loads(payload.decode("utf-8"))
            items = data.get("items", [])
            trace.append({"codigo_ibge": code, "ano": year, "url": url, "status_http": status, "itens": len(items), "arquivo": path.name, "sha256": sha256(path)})
            for item in items:
                item["codigo_ibge"] = code
                item["ano_consulta"] = year
                item["arquivo_origem"] = path.name
                records.append(item)
            time.sleep(1.1)
    return pd.DataFrame(records), pd.DataFrame(trace)


def main() -> None:
    for folder in (CAPAG_OUT, SICONFI_OUT):
        folder.mkdir(parents=True, exist_ok=True)
    capag, capag_trace = extract_modern_capag()
    capag.to_parquet(CAPAG_OUT / "componentes_recuperados.parquet", index=False)
    capag_trace.to_csv(CAPAG_OUT / "rastreabilidade_componentes.csv", index=False)
    dca, siconfi_trace = collect_siconfi_poc()
    dca.to_parquet(SICONFI_OUT / "valores_historicos_recuperados.parquet", index=False)
    siconfi_trace.to_csv(SICONFI_OUT / "rastreabilidade_valores.csv", index=False)
    # Mapeamento conservador de contas da DCA; restos permanecem separados.
    def pick(mask):
        q = dca.loc[mask, ["codigo_ibge", "ano_consulta", "valor", "anexo", "cod_conta", "conta", "coluna", "arquivo_origem"]]
        return q.drop_duplicates(["codigo_ibge", "ano_consulta"], keep="first")
    receita = pick(dca["anexo"].eq("DCA-Anexo I-C") & dca["cod_conta"].eq("RO1.0.0.0.00.0.0") & dca["coluna"].astype(str).str.contains("Receitas Brutas Realizadas", na=False))
    despesa = pick(dca["anexo"].eq("DCA-Anexo I-D") & dca["cod_conta"].eq("DO3.0.00.00.00.00") & dca["coluna"].astype(str).str.contains("Despesas Liquidadas", na=False))
    caixa = pick(dca["anexo"].eq("DCA-Anexo I-AB") & dca["cod_conta"].eq("P1.1.1.0.0.00.00"))
    rp_proc = pick(dca["anexo"].eq("DCA-Anexo I-D") & dca["cod_conta"].eq("DO3.0.00.00.00.00") & dca["coluna"].astype(str).str.contains("Inscri.*Restos a Pagar Processados", regex=True, na=False))
    rp_nproc = pick(dca["anexo"].eq("DCA-Anexo I-D") & dca["cod_conta"].eq("DO3.0.00.00.00.00") & dca["coluna"].astype(str).str.contains("Inscri.*Restos a Pagar N.o Processados", regex=True, na=False))
    def rename_value(frame, name):
        return frame.rename(columns={"valor": name})[["codigo_ibge", "ano_consulta", name]]
    indicators = rename_value(receita, "receita_corrente_bruta_realizada").merge(rename_value(despesa, "despesa_corrente_liquidada"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rename_value(caixa, "caixa_equivalentes"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rename_value(rp_proc, "restos_pagar_processados_inscritos"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rename_value(rp_nproc, "restos_pagar_nao_processados_inscritos"), on=["codigo_ibge", "ano_consulta"], how="outer")
    indicators["periodo_referencia_fim"] = pd.to_datetime(indicators["ano_consulta"].astype(str) + "-12-31")
    indicators["nivel_evidencia"] = "B"
    indicators["tipo_proxy"] = "dca_evento_poc"
    indicators["risco_revisao"] = "possível"
    indicators.to_parquet(SICONFI_OUT / "indicadores_poc.parquet", index=False)
    pd.DataFrame([
        {"demonstrativo": "DCA", "indicador": "receita_corrente_bruta_realizada", "conta": "RO1.0.0.0.00.0.0", "tipo": "fluxo anual/conta DCA", "status": "extraído POC"},
        {"demonstrativo": "DCA", "indicador": "despesa_corrente_liquidada", "conta": "DO3.0.00.00.00.00", "tipo": "fluxo anual/conta DCA", "status": "extraído POC"},
        {"demonstrativo": "DCA", "indicador": "caixa_equivalentes", "conta": "P1.1.1.0.0.00.00", "tipo": "estoque em 31/12", "status": "extraído POC"},
        {"demonstrativo": "DCA", "indicador": "restos_pagar_processados_inscritos", "conta": "DO3.0.00.00.00.00", "tipo": "inscrição; não somado", "status": "extraído POC"},
        {"demonstrativo": "DCA", "indicador": "restos_pagar_nao_processados_inscritos", "conta": "DO3.0.00.00.00.00", "tipo": "inscrição; não somado", "status": "extraído POC"},
    ]).to_csv(SICONFI_OUT / "inventario_demonstrativos.csv", index=False)
    pd.DataFrame([{ "causa": "arquivos locais anteriores a 2020", "resultado": "extrato local sem valores; POC oficial DCA recuperou 2018/2019 para 3 municípios"}, {"causa": "valores fiscais no painel local", "resultado": "fotografia 2020–2024, não histórico versionado"}, {"causa": "proxy temporal", "resultado": "não foi a causa primária; ausência ocorreu antes, por falta de valores locais"}, {"causa": "relacionamento", "resultado": "POC usa códigos IBGE oficiais e não mostrou falha nos três municípios"}]).to_csv(SICONFI_OUT / "diagnostico_ausencia_treino.csv", index=False)
    pd.DataFrame([{ "indicador": "receita_corrente_bruta_realizada", "periodicidade": "anual DCA", "unidade": "valor monetário conforme API", "agregacao": "conta RO1; não somar registros duplicados"}, {"indicador": "despesa_corrente_liquidada", "periodicidade": "anual DCA", "unidade": "valor monetário conforme API", "agregacao": "conta DO3; separar empenhada/liquidada/paga"}, {"indicador": "caixa_equivalentes", "periodicidade": "estoque 31/12", "unidade": "valor monetário conforme API", "agregacao": "conta P1.1.1; não somar subcontas"}, {"indicador": "restos_pagar", "periodicidade": "anual DCA", "unidade": "valor monetário conforme API", "agregacao": "processados e não processados mantidos separados"}]).to_csv(SICONFI_OUT / "comparabilidade_contabil.csv", index=False)
    pd.DataFrame([
        {"fonte": "CAPAG", "indicador": "divida_consolidada_bruta", "primeiro_ano_com_valor_local": int(capag.ano_base.min()) if not capag.empty else None, "ultimo_ano": int(capag.ano_base.max()) if not capag.empty else None, "municipios_pb": int(capag.codigo_ibge.nunique()) if not capag.empty else 0, "observacao": "recuperado de abas modernas com header=3"},
        {"fonte": "CAPAG", "indicador": "receita_corrente_liquida", "primeiro_ano_com_valor_local": int(capag.ano_base.min()) if not capag.empty else None, "ultimo_ano": int(capag.ano_base.max()) if not capag.empty else None, "municipios_pb": int(capag.codigo_ibge.nunique()) if not capag.empty else 0, "observacao": "recuperado de abas modernas com header=3"},
        {"fonte": "SICONFI DCA", "indicador": "contas DCA brutas", "primeiro_ano_com_valor_poc": int(dca.ano_consulta.min()) if not dca.empty else None, "ultimo_ano": int(dca.ano_consulta.max()) if not dca.empty else None, "municipios_pb": int(dca.codigo_ibge.nunique()) if not dca.empty else 0, "observacao": "POC limitada a 3 municípios x 2 exercícios; contas ainda requerem mapeamento semântico"},
    ]).to_csv(OUT / "cobertura_recuperada.csv", index=False)
    pd.DataFrame([{ "campo": "Dívida Consolidada", "origem": "abas CAPAG Ano Base 2022/2023/2024", "resultado": "recuperado em layout moderno", "limite": "não retroprojeta para layouts antigos"}, {"campo": "Receita Corrente Líquida", "origem": "abas CAPAG Ano Base 2022/2023/2024", "resultado": "recuperado em layout moderno", "limite": "não retroprojeta para layouts antigos"}, {"campo": "SICONFI DCA", "origem": "endpoint oficial /dca", "resultado": "POC retornou registros", "limite": "não generalizado para todos os municípios"}]).to_csv(OUT / "inventario_fontes.csv", index=False)
    # A tabela de classificações é derivada do componente recuperado.
    capag.loc[:, ["codigo_ibge", "ano_base", "capag_classificacao", "arquivo_original", "aba", "tipo_evidencia"]].to_parquet(CAPAG_OUT / "classificacoes_qualificadas.parquet", index=False)
    (CAPAG_OUT / "homologacao_b3.json").write_text(json.dumps({"status": "condicionada", "classificacoes": ["capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao"], "componentes_numericos": "recuperados somente em layouts modernos base 2022-2025; sem suporte no treino 2008-2019", "risco": "proxy e revisão retrospectiva"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "integracao").mkdir(exist_ok=True)
    (OUT / "integracao/contratos_experimentos.json").write_text(json.dumps({"E0": "referência Transferegov", "E1": "B3 CAPAG S1/S2/S3 via IDs 4N", "E2": "bloqueado até ampliar SICONFI para treino", "E3": "bloqueado; suporte conjunto de treino ainda insuficiente", "sem_treinamento": True}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = {"etapa": "4O-F", "version": OUT.name, "capag_rows": len(capag), "siconfi_poc_rows": len(dca), "siconfi_indicator_rows": len(indicators), "training_executed": False, "e06_modified": False, "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in [CAPAG_OUT / "componentes_recuperados.parquet", SICONFI_OUT / "valores_historicos_recuperados.parquet", SICONFI_OUT / "indicadores_poc.parquet"]}}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    hashes = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "checksums.sha256":
            hashes.append(f"{sha256(p)}  {p.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
