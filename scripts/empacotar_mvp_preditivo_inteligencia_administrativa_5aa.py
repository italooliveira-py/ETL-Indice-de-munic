"""Empacota as edições restrita e pública do MVP preditivo 5AA."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

try:
    from scripts.gerar_resultados_5aa import VERSION_5AA, generate_results
except ModuleNotFoundError:  # execução direta
    from gerar_resultados_5aa import VERSION_5AA, generate_results


VERSION_5Y = "5y1a9e3b7d5f0c2e6a8b"
VERSION_5Z = "5z_20261204_r2"
M1_ID = "M1_RandomForest_log1p_com_ibge"
M2_ID = "M2_RandomForest_log1p_sem_ibge"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _copy(source: Path, target: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _verify_5y(root: Path) -> tuple[dict, Path]:
    source = root / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / VERSION_5Y
    manifest = json.loads((source / "manifesto.json").read_text(encoding="utf-8"))
    if manifest.get("stage") != "5Y" or manifest.get("model_deserialization") is not True:
        raise ValueError("Manifesto 5Y não autorizado para pacote restrito")
    for model_id in (M1_ID, M2_ID):
        model = source / "modelos" / f"{model_id}.joblib"
        if _sha256(model) != manifest["model_hashes"][model_id]:
            raise ValueError(f"Hash 5Y divergente: {model}")
    return manifest, source


def _write_checksums(package: Path) -> dict[str, str]:
    checksums = {
        _relative(path, package): _sha256(path)
        for path in sorted(package.rglob("*"))
        if path.is_file() and path.name not in {"manifesto_5aa.json", "checksums.sha256"}
    }
    target = package / "manifestos" / "checksums.sha256"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(f"{digest}  {relative}\n" for relative, digest in checksums.items()), encoding="utf-8")
    return checksums


def _zip(package: Path) -> Path:
    target = package.parent / f"{package.name}.zip"
    if target.exists():
        raise FileExistsError(target)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(package.rglob("*")):
            if path.is_file():
                archive.write(path, _relative(path, package))
    target.with_name(target.name + ".sha256").write_text(f"{_sha256(target)}  {target.name}\n", encoding="utf-8")
    return target


def build_distribution(
    root: Path | str,
    output_root: Path | str,
    version: str,
    *,
    restricted: bool,
    results_dir: Path | str | None = None,
) -> Path:
    root = Path(root).resolve()
    output_root = Path(output_root).resolve()
    package = output_root / version
    if package.exists() or (output_root / f"{version}.zip").exists():
        raise FileExistsError(f"Distribuição 5AA já existe: {package}")
    package.mkdir(parents=True)
    model_manifest, model_source = _verify_5y(root)

    if results_dir is None:
        results_dir = root / "dados" / "analitico" / "mvp_preditivo_inteligencia_administrativa_5aa" / "versoes" / VERSION_5AA
    results = Path(results_dir).resolve()
    if not results.exists():
        generate_results(root, model_source, results)
    for source in sorted(results.rglob("*")):
        if source.is_file():
            _copy(source, package / "resultados" / source.relative_to(results))

    docs = root / "docs" / "distribuicao_5aa"
    for source in sorted(docs.glob("*.json")):
        _copy(source, package / "contratos" / source.name)
    for source in sorted(docs.glob("*.md")):
        _copy(source, package / "documentacao" / source.name)
    _copy(root / "scripts" / "servico_inferencia_inteligencia_administrativa_5aa.py", package / "motor" / "servico_inferencia_inteligencia_administrativa_5aa.py")
    _copy(root / "scripts" / "consumir_inteligencia_administrativa_5z.py", package / "motor" / "consumir_inteligencia_administrativa_5z.py")
    _copy(root / "scripts" / "gerar_resultados_5aa.py", package / "motor" / "gerar_resultados_5aa.py")
    _copy(root / "tests" / "test_pacote_5aa_instalado.py", package / "testes" / "test_pacote_5aa_instalado.py")

    if restricted:
        for model_id in (M1_ID, M2_ID):
            _copy(model_source / "modelos" / f"{model_id}.joblib", package / "modelos" / f"{model_id}.joblib")
        _copy(model_source / "metadados" / "ambiente_execucao.json", package / "metadados" / "ambiente_execucao.json")
        _copy(model_source / "comparacao" / "fato_comparacao_modelos.parquet", package / "metadados" / "categorias_modelos.parquet")
        model_record = {
            "stage": "5AA",
            "version": VERSION_5Y,
            "selected_model": M2_ID,
            "model_deserialization": True,
            "training_executed": True,
            "model_hashes": {model_id: model_manifest["model_hashes"][model_id] for model_id in (M1_ID, M2_ID)},
            "source_versions": {"5Y": VERSION_5Y, "5Z": VERSION_5Z},
            "operational_validation": False,
        }
        model_manifest_path = package / "manifestos" / "manifesto_modelos_5aa.json"
        model_manifest_path.parent.mkdir(parents=True, exist_ok=True)
        model_manifest_path.write_text(json.dumps(model_record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    five_z_zip = root / "dados" / "distribuicao" / "inteligencia_administrativa" / "versoes" / f"{VERSION_5Z}.zip"
    manifest = {
        "product": "INTELIGÊNCIA ADMINISTRATIVA — MVP PREDITIVO 5AA",
        "version": version,
        "restricted": restricted,
        "status": "MVP_EXPERIMENTAL_FUNCIONAL" if restricted else "MVP_PREDITIVO_PARCIAL",
        "source_versions": {"5Y": VERSION_5Y, "5Z": VERSION_5Z, "5P": "5p1a9e3b7d5f0c2e6a8b", "5X": "5x1a9e3b7d5f0c2e6a8b"},
        "five_z_sha256": _sha256(five_z_zip),
        "models_included": restricted,
        "joblib_count": 2 if restricted else 0,
        "no_fiscal_data": True,
        "scenarios_calibrated": False,
        "validacao_prospectiva": "VALIDACAO_PROSPECTIVA_NAO_DISPONIVEL",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dependencies": {"python": ".".join(map(str, sys.version_info[:3]))},
    }
    manifest["checksums"] = _write_checksums(package)
    manifest_path = package / "manifestos" / "manifesto_5aa.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest["checksums"] = _write_checksums(package)
    manifest["zip_file"] = f"{version}.zip"
    manifest["zip_sha256_sidecar"] = f"{version}.zip.sha256"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # O manifesto não entra no próprio mapa para evitar checksum circular.
    _zip(package)
    return package


if __name__ == "__main__":
    repository = Path(__file__).resolve().parents[1]
    destination = repository / "dados" / "distribuicao" / "inteligencia_administrativa" / "versoes"
    print(build_distribution(repository, destination, "5aa_mvp_preditivo_20261204_r2", restricted=True))
