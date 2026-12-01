"""Monta uma lista explícita e auditável para o staging da publicação.

Não executa comandos Git. O manifesto produzido exclui deliberadamente o
próprio arquivo para evitar uma autorreferência de hash.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/continuidade_2026/manifesto_artefatos_auditoria_atualizado.csv"
CLASSIFICATION = ROOT / "docs/continuidade_2026/classificacao_artefatos_analiticos.csv"
OUTPUT = ROOT / "docs/continuidade_2026/manifesto_staging_final.csv"
SCRIPT_PATHS = {
    "scripts/auditar_publicacao.py",
    "scripts/preparar_staging_publicacao.py",
}
EXTRA_PATHS = {
    "docs/continuidade_2026/auditoria_joblib_5q.csv": "auditoria estática dos joblibs; nenhum foi desserializado",
    "docs/continuidade_2026/classificacao_artefatos_analiticos.csv": "classificação individual dos 463 artefatos analíticos",
    "docs/continuidade_2026/manifesto_artefatos_auditoria_atualizado.csv": "inventário geral com hashes atuais",
    "docs/continuidade_2026/PLANO_RECUPERACAO_DADOS_GRANDES.md": "dados grandes fora do versionamento e recuperação",
    "docs/continuidade_2026/sanitizados/manifesto_5f_relativo.json": "cópia relativa; não substitui o manifesto 5F congelado",
}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def add(rows: dict[str, dict[str, str]], path: str, category: str, note: str) -> None:
    normalized = path.replace("\\", "/")
    if normalized in rows:
        return
    absolute = ROOT / normalized
    if not absolute.is_file():
        raise FileNotFoundError(normalized)
    rows[normalized] = {
        "caminho": normalized,
        "origem": category,
        "staging": "aprovado_condicionado" if normalized.endswith(".joblib") else "aprovado",
        "tamanho_bytes": str(absolute.stat().st_size),
        "sha256": digest(absolute),
        "observacao": note,
    }


def main() -> None:
    with SOURCE.open(newline="", encoding="utf-8-sig") as handle:
        inventory = list(csv.DictReader(handle))
    with CLASSIFICATION.open(newline="", encoding="utf-8-sig") as handle:
        classifications = {row["caminho"]: row for row in csv.DictReader(handle)}

    rows: dict[str, dict[str, str]] = {}
    for item in inventory:
        path = item["caminho"]
        if item["grupo"] == "A":
            add(rows, path, "A_codigo_documentacao_testes", "candidato A; especificação sanitizada quando aplicável")
        elif item["grupo"] == "B":
            classification = classifications[path]
            if classification["decisao_staging"] in {"replace_with_sanitized_copy", "hold_outside_commit"}:
                continue
            add(rows, path, "B_" + classification["categoria_publicacao"], classification["justificativa"])

    for path, note in EXTRA_PATHS.items():
        add(rows, path, "continuidade_2026", note)
    for path in SCRIPT_PATHS:
        add(rows, path, "auditoria_reexecutavel", "script sem treinamento, coleta ou operação Git")

    fields = ["caminho", "origem", "staging", "tamanho_bytes", "sha256", "observacao"]
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows[path] for path in sorted(rows))
    print(f"staged_candidates={len(rows)}")
    print(f"bytes={sum(int(row['tamanho_bytes']) for row in rows.values())}")
    print("self_hash_excluded=true")


if __name__ == "__main__":
    main()
