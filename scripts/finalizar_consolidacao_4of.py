"""Finaliza artefatos 4O-F a partir dos arquivos POC já preservados."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados/analitico/consolidacao_fiscal_multibase/versoes/4of1a7c9e3b5d0f2e6a8c"
CAPAG = OUT / "capag"
SICONFI = OUT / "siconfi"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    dca = pd.concat([pd.DataFrame(json.loads(p.read_text(encoding="utf-8")).get("items", [])).assign(codigo_ibge=p.name.split("_")[1], ano_consulta=int(p.stem.split("_")[-1]), arquivo_origem=p.name) for p in sorted(SICONFI.glob("dca_*.json"))], ignore_index=True)
    dca.to_parquet(SICONFI / "valores_historicos_recuperados.parquet", index=False)
    def pick(mask):
        q = dca.loc[mask, ["codigo_ibge", "ano_consulta", "valor", "anexo", "cod_conta", "conta", "coluna", "arquivo_origem"]]
        return q.drop_duplicates(["codigo_ibge", "ano_consulta"], keep="first")
    receita = pick(dca.anexo.eq("DCA-Anexo I-C") & dca.cod_conta.eq("RO1.0.0.0.00.0.0") & dca.coluna.astype(str).str.contains("Receitas Brutas Realizadas", na=False))
    despesa = pick(dca.anexo.eq("DCA-Anexo I-D") & dca.cod_conta.eq("DO3.0.00.00.00.00") & dca.coluna.astype(str).str.contains("Despesas Liquidadas", na=False))
    caixa = pick(dca.anexo.eq("DCA-Anexo I-AB") & dca.cod_conta.eq("P1.1.1.0.0.00.00"))
    rp_proc = pick(dca.anexo.eq("DCA-Anexo I-D") & dca.cod_conta.eq("DO3.0.00.00.00.00") & dca.coluna.astype(str).str.contains("Inscri.*Restos a Pagar Processados", regex=True, na=False))
    rp_nproc = pick(dca.anexo.eq("DCA-Anexo I-D") & dca.cod_conta.eq("DO3.0.00.00.00.00") & dca.coluna.astype(str).str.contains("Inscri.*Restos a Pagar N.o Processados", regex=True, na=False))
    def rv(frame, name): return frame.rename(columns={"valor": name})[["codigo_ibge", "ano_consulta", name]]
    ind = rv(receita, "receita_corrente_bruta_realizada").merge(rv(despesa, "despesa_corrente_liquidada"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rv(caixa, "caixa_equivalentes"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rv(rp_proc, "restos_pagar_processados_inscritos"), on=["codigo_ibge", "ano_consulta"], how="outer").merge(rv(rp_nproc, "restos_pagar_nao_processados_inscritos"), on=["codigo_ibge", "ano_consulta"], how="outer")
    ind["periodo_referencia_fim"] = pd.to_datetime(ind.ano_consulta.astype(str) + "-12-31")
    ind["nivel_evidencia"] = "B"; ind["tipo_proxy"] = "dca_evento_poc"; ind["risco_revisao"] = "possível"
    ind.to_parquet(SICONFI / "indicadores_poc.parquet", index=False)
    pd.DataFrame([
        {"demonstrativo": "DCA", "indicador": "receita_corrente_bruta_realizada", "conta": "RO1.0.0.0.00.0.0", "tipo": "fluxo anual; receitas brutas realizadas"},
        {"demonstrativo": "DCA", "indicador": "despesa_corrente_liquidada", "conta": "DO3.0.00.00.00.00", "tipo": "fluxo anual; despesas liquidadas"},
        {"demonstrativo": "DCA", "indicador": "caixa_equivalentes", "conta": "P1.1.1.0.0.00.00", "tipo": "estoque em 31/12"},
        {"demonstrativo": "DCA", "indicador": "restos_pagar_processados_inscritos", "conta": "DO3.0.00.00.00.00", "tipo": "inscrição; mantido separado"},
        {"demonstrativo": "DCA", "indicador": "restos_pagar_nao_processados_inscritos", "conta": "DO3.0.00.00.00.00", "tipo": "inscrição; mantido separado"},
    ]).to_csv(SICONFI / "inventario_demonstrativos.csv", index=False)
    pd.DataFrame([{ "causa": "arquivos locais anteriores a 2020", "resultado": "extrato local sem valores; POC oficial DCA recuperou 2018/2019 para 3 municípios"}, {"causa": "proxy temporal", "resultado": "não foi a causa primária; valores faltavam antes da seleção"}, {"causa": "relacionamento", "resultado": "POC com códigos IBGE oficiais; sem falha nos três municípios"}]).to_csv(SICONFI / "diagnostico_ausencia_treino.csv", index=False)
    pd.DataFrame([{ "indicador": "receita_corrente_bruta_realizada", "comparabilidade": "DCA RO1; não somar linhas duplicadas"}, {"indicador": "despesa_corrente_liquidada", "comparabilidade": "DCA DO3; separar empenhada/liquidada/paga"}, {"indicador": "caixa_equivalentes", "comparabilidade": "estoque P1.1.1 em 31/12; não somar subcontas"}, {"indicador": "restos_pagar", "comparabilidade": "processados e não processados separados; sem total artificial"}]).to_csv(SICONFI / "comparabilidade_contabil.csv", index=False)
    capag = pd.read_parquet(CAPAG / "componentes_recuperados.parquet")
    capag[["codigo_ibge", "ano_base", "capag_classificacao", "arquivo_original", "aba", "tipo_evidencia"]].to_parquet(CAPAG / "classificacoes_qualificadas.parquet", index=False)
    (CAPAG / "homologacao_b3.json").write_text(json.dumps({"status": "condicionada", "classificacoes": ["capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao"], "componentes_numericos": "recuperados em layouts modernos base 2022-2025; sem suporte no treino 2008-2019", "risco": "proxy e revisão retrospectiva"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "integracao").mkdir(exist_ok=True)
    (OUT / "integracao/contratos_experimentos.json").write_text(json.dumps({"E0": "referência Transferegov", "E1": "B3 CAPAG S1/S2/S3", "E2": "bloqueado até ampliar SICONFI para treino", "E3": "bloqueado; suporte conjunto de treino insuficiente", "sem_treinamento": True}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = {"etapa": "4O-F", "version": OUT.name, "capag_rows": len(capag), "siconfi_poc_rows": len(dca), "siconfi_indicator_rows": len(ind), "training_executed": False, "e06_modified": False}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(p)}  {p.relative_to(OUT).as_posix()}" for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "checksums.sha256") + "\n", encoding="utf-8")


if __name__ == "__main__": main()
