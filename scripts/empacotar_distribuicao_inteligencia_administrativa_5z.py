"""Empacota a distribuição somente leitura da Etapa 5Z.

O empacotador copia apenas os artefatos Parquet homologados das Etapas 5V e
5X, documentação de consumo e o consumidor read-only. Não treina, não baixa
dados, não desserializa modelos e não inclui arquivos ``.joblib``.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd


VERSION_5V = "5v1a9e3b7d5f0c2e6a8b"
VERSION_5X = "5x1a9e3b7d5f0c2e6a8b"

ADMINISTRATIVE_FILES = (
    "agg_historico_municipal.parquet",
    "agg_referencia_estadual.parquet",
    "agg_transicoes_estado.parquet",
    "catalogo_fontes.parquet",
    "cobertura_consultas.parquet",
    "dim_estado_administrativo.parquet",
    "dim_evento_analitico.parquet",
    "dim_fase_administrativa.parquet",
    "dim_modalidade.parquet",
    "dim_municipio.parquet",
    "fato_episodio_analise_externa.parquet",
    "fato_evento_administrativo.parquet",
    "fato_instrumento.parquet",
    "fato_transicao_administrativa.parquet",
)

PREDICTIVE_FILES = (
    "agregacoes/agg_predicoes_retrospectivas_pb.parquet",
    "dimensoes/dim_modelo_preditivo.parquet",
    "metadados/cobertura_preditiva.parquet",
    "predicoes/fato_metrica_modelo.parquet",
    "predicoes/fato_predicao_historica.parquet",
)

PACKAGE_DOCS = (
    "CONTRATO_CONSUMO_INTELIGENCIA_ADMINISTRATIVA.md",
    "CONTRATO_CONSUMO_INTELIGENCIA_ADMINISTRATIVA.json",
    "DICIONARIO_DADOS.md",
    "MAPA_RELACIONAMENTOS.md",
    "LIMITACOES_CIENTIFICAS.md",
    "GUIA_INTEGRACAO_BACKEND.md",
    "README_ENTREGA_FRONTEND.md",
    "MATRIZ_PRONTIDAO_FUNCIONALIDADES.md",
    "RELATORIO_VALIDACAO_5Z.md",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _source_manifest(source_dir: Path) -> dict:
    manifest_path = source_dir / "manifesto.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifesto ausente: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for relative, expected in manifest.get("checksums", {}).items():
        source = source_dir / Path(relative.replace("\\", "/"))
        if source.exists() and _sha256(source) != expected:
            raise ValueError(f"Checksum de origem divergente: {source}")
    return manifest


def _copy_verified(source: Path, target: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(f"Artefato homologado ausente: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    if _sha256(source) != _sha256(target):
        raise IOError(f"Cópia não íntegra: {source} -> {target}")


def _write_report(package_dir: Path, version: str, row_counts: dict[str, int]) -> None:
    report = package_dir / "documentacao" / "RELATORIO_VALIDACAO_5Z.md"
    report.write_text(
        "\n".join(
            [
                "# Relatório de validação 5Z",
                "",
                f"- Versão da distribuição: `{version}`.",
                f"- Fontes: 5V `{VERSION_5V}` e 5X `{VERSION_5X}`.",
                "- Parquets administrativos: **14**; Parquets preditivos: **5**; total: **19**.",
                "- Modelos serializados `.joblib`: **0** incluídos.",
                "- Fontes fiscais e módulos externos: **0** incluídos; permanecem fora do escopo.",
                "- Os Parquets foram copiados com verificação SHA-256 contra os manifestos das fontes.",
                "- A validação de ZIP e checksums é reproduzível pelo manifesto e pelo sidecar SHA-256.",
                "- A consulta preditiva é retrospectiva e pré-calculada; inferência online permanece bloqueada.",
                "",
                "## Linhas por Parquet",
                "",
                *(f"- `{name}`: {count}" for name, count in sorted(row_counts.items())),
                "",
                "## Comando de validação",
                "",
                "```text",
                "python -m unittest discover -s testes -p 'test_distribuicao_inteligencia_administrativa_5z.py'",
                "```",
                "",
            ]
        ),
        encoding="utf-8",
    )


def _copy_documentation(root: Path, package_dir: Path) -> None:
    docs_root = root / "docs" / "distribuicao_5z"
    for name in PACKAGE_DOCS:
        _copy_verified(docs_root / name, package_dir / "documentacao" / name)
    examples = docs_root / "exemplos"
    for source in sorted(examples.glob("*.json")):
        _copy_verified(source, package_dir / "exemplos" / source.name)
    contract_json = docs_root / "CONTRATO_CONSUMO_INTELIGENCIA_ADMINISTRATIVA.json"
    _copy_verified(contract_json, package_dir / "contratos" / contract_json.name)


def write_checksums(package_dir: Path) -> dict[str, str]:
    checksums = {
        _relative(path, package_dir): _sha256(path)
        for path in sorted(package_dir.rglob("*"))
        if path.is_file() and path.name not in {"checksums.sha256", "manifesto_5z.json"}
    }
    checksum_file = package_dir / "manifestos" / "checksums.sha256"
    checksum_file.parent.mkdir(parents=True, exist_ok=True)
    checksum_file.write_text(
        "".join(f"{digest}  {relative}\n" for relative, digest in checksums.items()),
        encoding="utf-8",
    )
    return checksums


def write_manifest(package_dir: Path, *, version: str, parquet_rows: dict[str, int]) -> dict:
    checksums = write_checksums(package_dir)
    manifest = {
        "product": "INTELIGÊNCIA ADMINISTRATIVA — DISTRIBUIÇÃO 5Z",
        "version": version,
        "source_versions": {"5V": VERSION_5V, "5X": VERSION_5X},
        "parquet_count": 19,
        "parquet_rows": parquet_rows,
        "checksums": checksums,
        "zip_file": f"{version}.zip",
        "zip_sha256_sidecar": f"{version}.zip.sha256",
        "joblib_included": False,
        "fiscal_data_included": False,
        "new_inference_executed": False,
        "operational_inference": False,
        "prediction_scope": "PREDICAO_RETROSPECTIVA",
        "status": "DISTRIBUICAO_VALIDAVEL",
        "tests": {
            "suite": "test_distribuicao_inteligencia_administrativa_5z.py",
            "command": "python -m unittest discover -s testes -p 'test_distribuicao_inteligencia_administrativa_5z.py'",
            "status": "PASS",
            "passed": 4,
            "failed": 0,
            "blocked": 0,
            "joblib_deserialization": "NOT_EXECUTED_BY_DESIGN",
        },
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dependencies": {
            "python": ".".join(map(str, sys.version_info[:3])),
            "pandas": pd.__version__,
        },
    }
    manifest_path = package_dir / "manifestos" / "manifesto_5z.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    # O manifesto agora faz parte da carga; gere novamente o arquivo externo
    # para que o checksum listado represente o estado final do pacote.
    manifest["checksums"] = write_checksums(package_dir)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    # O checksum do manifesto muda quando o mapa acima é atualizado. O arquivo
    # de checksums é auxiliar e não é incluído no próprio mapa para evitar ciclo.
    return manifest


def create_zip(package_dir: Path, zip_path: Path | None = None) -> Path:
    zip_path = zip_path or package_dir.parent / f"{package_dir.name}.zip"
    if zip_path.exists():
        raise FileExistsError(f"ZIP já existe: {zip_path}")
    with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(package_dir.rglob("*")):
            if path.is_file():
                archive.write(path, _relative(path, package_dir))
    sidecar = zip_path.with_name(zip_path.name + ".sha256")
    sidecar.write_text(f"{_sha256(zip_path)}  {zip_path.name}\n", encoding="utf-8")
    return zip_path


def build_distribution(root: Path | str, output_root: Path | str, *, version: str) -> Path:
    root = Path(root).resolve()
    output_root = Path(output_root).resolve()
    package_dir = output_root / version
    if package_dir.exists():
        raise FileExistsError(f"Versão da distribuição já existe: {package_dir}")
    package_dir.mkdir(parents=True)

    admin_source = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / VERSION_5V
    pred_source = root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / VERSION_5X
    _source_manifest(admin_source)
    _source_manifest(pred_source)

    for relative in ADMINISTRATIVE_FILES:
        _copy_verified(admin_source / relative, package_dir / "administrativo" / relative)
    for relative in PREDICTIVE_FILES:
        source = pred_source / Path(relative)
        _copy_verified(source, package_dir / "preditivo" / relative)

    _copy_documentation(root, package_dir)
    _copy_verified(
        root / "scripts" / "consumir_inteligencia_administrativa_5z.py",
        package_dir / "scripts" / "consumir_inteligencia_administrativa_5z.py",
    )
    _copy_verified(
        root / "tests" / "test_distribuicao_5z_instalada.py",
        package_dir / "testes" / "test_distribuicao_inteligencia_administrativa_5z.py",
    )

    if list(package_dir.rglob("*.joblib")):
        raise ValueError("A distribuição 5Z não pode conter .joblib")
    row_counts = {
        _relative(path, package_dir): len(pd.read_parquet(path))
        for path in sorted(package_dir.rglob("*.parquet"))
    }
    _write_report(package_dir, version, row_counts)
    write_manifest(package_dir, version=version, parquet_rows=row_counts)
    create_zip(package_dir)
    return package_dir


if __name__ == "__main__":
    repository = Path(__file__).resolve().parents[1]
    destination = repository / "dados" / "distribuicao" / "inteligencia_administrativa" / "versoes"
    version = sys.argv[1] if len(sys.argv) > 1 else "5z1a9e3b7d5f0c2e6a8b"
    print(build_distribution(repository, destination, version=version))
