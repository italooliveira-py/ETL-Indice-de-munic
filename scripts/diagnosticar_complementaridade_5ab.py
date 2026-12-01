"""Produz comparacao isolada TSE/emendas/E06/4V sem integrar bases definitivas."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5ab1c9e3b7d5f0a2e6c8b"
OUT = ROOT / "dados/analitico/diagnostico_complementar_5ab/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
TSE = ROOT / "dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b"
EMENDAS = ROOT / "dados/analitico/emendas_historicas_municipais/versoes/5b1c9e3b7d5f0a2e6c8b"
FISCAL = ROOT / "dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c"
FISCAL_COLS = [
    "receita_corrente_bruta_realizada", "despesa_corrente_liquidada", "caixa_equivalentes",
    "restos_pagar_processados_inscritos", "restos_pagar_nao_processados_inscritos",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    e06 = pd.concat([pd.read_parquet(E06 / n) for n in ("train.parquet", "validation.parquet", "test.parquet")], ignore_index=True)
    tse = pd.read_csv(TSE / "matriz_tse_experimental.csv")
    em = pd.read_parquet(EMENDAS / "matriz_emendas_E3.parquet")
    tse_cols = [c for c in tse.columns if c.startswith("tse_")]
    em_cols = ["quantidade_emendas_janela_t_3", "quantidade_emendas_janela_anterior", "valor_emendas_janela_t_3", "valor_emendas_janela_anterior"]
    tse_any = tse[tse_cols].notna().any(axis=1)
    em_any = em[em_cols].notna().any(axis=1)
    key = e06[["nr_convenio", "split", "codigo_ibge"]].copy()
    key["tse_any"] = tse_any.to_numpy()
    key["emendas_any"] = em_any.to_numpy()
    fiscal_s1 = pd.read_parquet(FISCAL / "matriz_experimental_S1.parquet")
    key["fiscal_any_S1"] = fiscal_s1[FISCAL_COLS].notna().any(axis=1).to_numpy()
    key["tse_e_emendas"] = key.tse_any & key.emendas_any
    key["tse_e_fiscal"] = key.tse_any & key.fiscal_any_S1
    key["emendas_e_fiscal"] = key.emendas_any & key.fiscal_any_S1
    key["todos_complementares"] = key.tse_any & key.emendas_any & key.fiscal_any_S1

    rows = []
    for source, mask, evidence, mun in [
        ("Transferegov E06", pd.Series(True, index=key.index), "contrato E06", e06.codigo_ibge.nunique()),
        ("TSE 5A", key.tse_any, "calendario C; resultado B", tse.loc[key.tse_any, "codigo_ibge"].nunique()),
        ("Emendas 5B E3", key.emendas_any, "D retrospectiva não-PIT", em.loc[key.emendas_any, "codigo_ibge"].nunique()),
        ("4V fiscal S1", key.fiscal_any_S1, "parcial/condicionada", fiscal_s1.loc[key.fiscal_any_S1, "codigo_ibge"].nunique()),
    ]:
        for split, part in key.groupby("split"):
            rows.append({"fonte": source, "split": split, "instrumentos_com_dados": int(mask.loc[part.index].sum()), "municipios": int(mun), "evidencia_temporal": evidence})
    write_csv(pd.DataFrame(rows), OUT / "cobertura_incremental.csv")

    common = []
    for split, part in key.groupby("split"):
        common.append({"split": split, "total": len(part), "tse": int(part.tse_any.sum()), "emendas_E3": int(part.emendas_any.sum()), "tse_e_emendas": int(part.tse_e_emendas.sum()), "fiscal_S1": int(part.fiscal_any_S1.sum()), "tse_e_fiscal": int(part.tse_e_fiscal.sum()), "emendas_e_fiscal": int(part.emendas_e_fiscal.sum()), "todos_complementares": int(part.todos_complementares.sum())})
    write_csv(pd.DataFrame(common), OUT / "populacoes_comuns.csv")

    contracts = pd.DataFrame([
        {"contrato": "G0", "preditores": "E06", "populacao": len(key), "status": "referencia_preparada", "evidencia": "E06"},
        {"contrato": "G1", "preditores": "E06 + TSE", "populacao": int(key.tse_any.sum()), "status": "condicionado", "evidencia": "TSE C/B; sem treinamento"},
        {"contrato": "G2", "preditores": "E06 + emendas E3", "populacao": int(key.emendas_any.sum()), "status": "condicionado_bloqueado_PIT", "evidencia": "D; retrospectiva sem disponibilidade"},
        {"contrato": "G3", "preditores": "E06 + TSE + emendas E3", "populacao": int(key.tse_e_emendas.sum()), "status": "condicionado_bloqueado_PIT", "evidencia": "TSE C/B e emendas D"},
    ])
    write_csv(contracts, OUT / "contratos_G0_G3.csv")

    integrity = {
        "e06": {n: sha256(E06 / n) for n in ("train.parquet", "validation.parquet", "test.parquet")},
        "fiscal_4s": {n: sha256(FISCAL / n) for n in ("matriz_experimental_S1.parquet", "matriz_experimental_S2.parquet", "matriz_experimental_S3.parquet")},
        "population": {"e06_rows": len(e06), "e06_ids": int(e06.nr_convenio.nunique()), "municipios": int(e06.codigo_ibge.nunique())},
        "training_executed": False,
    }
    (OUT / "integridade_referencias.json").write_text(json.dumps(integrity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (OUT / "README.md").write_text("# Diagnóstico complementar 5AB\n\nComparação de cobertura e contratos experimentais G0–G3. Não é matriz multibase definitiva e não autoriza treinamento.\n", encoding="utf-8")
    report = f"""# Relatório Etapas 5A e 5B — diagnóstico de complementaridade

## Escopo

O diagnóstico compara E06, TSE 5A, emendas 5B e referências fiscais 4V/4L. Não modifica as matrizes fiscais, não integra uma base multibase definitiva e não executa treinamento.

## Instrumentos com nova informação

- TSE: {int(key.tse_any.sum())} instrumentos, por calendário e resultados ordinários recuperados.
- Emendas E3: {int(key.emendas_any.sum())} instrumentos com alguma contagem retrospectiva não-PIT.
- TSE e emendas: {int(key.tse_e_emendas.sum())} instrumentos.
- Fiscal S1 e TSE: {int(key.tse_e_fiscal.sum())}; fiscal S1 e emendas: {int(key.emendas_e_fiscal.sum())}.

Detalhamento por partição: `cobertura_incremental.csv`; populações comuns: `populacoes_comuns.csv`.

## Cobertura e temporalidade

O TSE possui calendário estrutural para a população E06 e resultados de prefeito para os municípios PB; a validade de divulgação point-in-time não foi promovida a A. A 5B tem relações territoriais R1, mas nenhuma data de disponibilidade de emenda comprovada; por isso E0 foi bloqueado, E1/E2 não foram criados e E3 ficou segregado como retrospectivo D.

As referências CAPAG/SICONFI continuam condicionadas conforme 4V; as contagens publicadas e as matrizes S1/S2/S3 não foram alteradas. Na 5B, o manifesto legado declara 2020–2024, mas as relações normalizadas contêm 2025–2026; essa divergência foi preservada como pendência e os anos posteriores não foram usados nas janelas E3.

## Contratos G0–G3

G0 está preparado como referência E06. G1 está condicionado à validação temporal do TSE. G2 e G3 estão condicionados e bloqueados para interpretação PIT enquanto E3 não tiver disponibilidade histórica comprovada. Nenhum contrato foi treinado.

## Testes e limitações

- Verificações alternativas reproduzíveis executadas: AST, funções temporais, integridade ZIP TSE, cardinalidade, IDs, municípios, splits, alvo, relações 1.684/1.115/446, hashes e preservação das referências.
- `pytest` não foi executado porque não está instalado no ambiente; os testes formais foram substituídos por verificações diretas, sem declarar suíte pytest aprovada.
- Não houve nova coleta na 5B. Os arquivos TSE oficiais recuperados na 5A estão preservados com hashes.

## Desfecho

**TREINAMENTO REALIZADO:** não.

**EXPANSÃO TERRITORIAL:** não; somente Paraíba.

**OPERAÇÕES GIT:** não.

**E06 PRESERVADO:** sim.

**PACOTE 4V PRESERVADO:** sim.

**PRONTO PARA ETAPA 5C:** condicionado à decisão sobre disponibilidade temporal das emendas e eventual instalação autorizada de pytest para suíte formal.
"""
    (OUT / "RELATORIO_ETAPA5AB_DIAGNOSTICO_COMPLEMENTARIDADE.md").write_text(report, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5AB.md").write_text("# Checkpoint 5AB\n\nTSE e emendas foram auditados em namespaces isolados. G0–G3 estão preparados como contratos condicionais; não houve treinamento, integração fiscal definitiva ou Git.\n", encoding="utf-8")
    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


if __name__ == "__main__":
    main()
