"""Gera os inventários derivados para a preparação controlada da publicação.

O script não acessa a rede, não desserializa modelos e não altera artefatos
científicos congelados. Ele apenas lê o manifesto da auditoria e produz a
classificação individual dos artefatos analíticos e uma fotografia atualizada
dos hashes dos candidatos.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT_MANIFEST = ROOT / "docs/continuidade_2026/manifesto_artefatos_auditoria.csv"
CLASSIFICATION = ROOT / "docs/continuidade_2026/classificacao_artefatos_analiticos.csv"
CURRENT_MANIFEST = ROOT / "docs/continuidade_2026/manifesto_artefatos_auditoria_atualizado.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def classify(row: dict[str, str]) -> tuple[str, str, str]:
    path = row["caminho"]
    suffix = Path(path).suffix.lower()
    if suffix == ".joblib":
        return (
            "dependente_revisao_licenca_conteudo_privacidade",
            "hold_outside_commit",
            "serializacao executavel; hash auditado estaticamente; nao desserializado; fora deste commit",
        )
    if path.endswith("viabilidade_validacao_temporal_5f/versoes/5f1a9e3b7d5f0c2e6a8b/manifesto.json"):
        return (
            "nao_publicavel_na_forma_atual",
            "replace_with_sanitized_copy",
            "manifesto congelado contem caminhos absolutos; copia relativa preserva o original",
        )
    if path.endswith("catalogo_estados_transicoes_5s/versoes/5s1a9e3b7d5f0c2e6a8b/mapa_estados_transicoes.html") or path.endswith("perfis_municipais_estados.csv"):
        return (
            "publicavel_dispensavel",
            "optional",
            "visualizacao/perfil auxiliar; nao indispensavel para reproducao do pacote",
        )
    return (
        "publicavel_necessario",
        "approve",
        "documentacao, metadado, contrato, resultado agregado ou checksum necessario",
    )


def main() -> None:
    with AUDIT_MANIFEST.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    analytic = [row for row in rows if row["grupo"] == "B"]
    fields = [
        "caminho",
        "tamanho_bytes",
        "sha256",
        "tipo",
        "etapa_namespace",
        "categoria_publicacao",
        "decisao_staging",
        "justificativa",
    ]
    with CLASSIFICATION.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in analytic:
            category, decision, reason = classify(row)
            writer.writerow(
                {
                    "caminho": row["caminho"],
                    "tamanho_bytes": row["tamanho_bytes"],
                    "sha256": row["sha256"],
                    "tipo": row["tipo"],
                    "etapa_namespace": row["etapa_namespace"],
                    "categoria_publicacao": category,
                    "decisao_staging": decision,
                    "justificativa": reason,
                }
            )

    current_fields = list(rows[0])
    with CURRENT_MANIFEST.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=current_fields)
        writer.writeheader()
        for row in rows:
            path = ROOT / row["caminho"]
            if path.exists() and path.is_file():
                row["tamanho_bytes"] = str(path.stat().st_size)
                row["sha256"] = sha256(path)
            writer.writerow(row)

    counts: dict[str, int] = {}
    for row in analytic:
        category, _, _ = classify(row)
        counts[category] = counts.get(category, 0) + 1
    print(f"analiticos={len(analytic)}")
    for key in sorted(counts):
        print(f"{key}={counts[key]}")


if __name__ == "__main__":
    main()
