from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


VERSION = "5v1a9e3b7d5f0c2e6a8b"


def _read(package: Path, name: str) -> pd.DataFrame:
    return pd.read_parquet(package / f"{name}.parquet")


def build_dossier(root: Path | str, codigo_ibge: str, modalidade: str, version: str = VERSION) -> dict[str, Any]:
    root = Path(root).resolve()
    package = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / version
    code = str(codigo_ibge).zfill(7)
    instruments = _read(package, "fato_instrumento")
    events = _read(package, "fato_evento_administrativo")
    transitions = _read(package, "fato_transicao_administrativa")
    municipal = _read(package, "agg_historico_municipal")
    reference = _read(package, "agg_referencia_estadual")
    selected_instruments = instruments[(instruments["codigo_ibge"] == code) & (instruments["modalidade"] == modalidade)]
    selected_ids = set(selected_instruments["instrument_id"].astype(str))
    selected_events = events[events["instrument_id"].astype(str).isin(selected_ids)]
    selected_transitions = transitions[transitions["instrument_id"].astype(str).isin(selected_ids)]
    selected_municipal = municipal[(municipal["codigo_ibge"] == code) & (municipal["modalidade"] == modalidade)]
    return {
        "produto": "INTELIGÊNCIA ADMINISTRATIVA",
        "codigo_ibge": code,
        "modalidade": modalidade,
        "cobertura": "OBSERVADO" if len(selected_instruments) else "SEM_OBSERVACOES",
        "instrumentos": int(len(selected_instruments)),
        "eventos": int(len(selected_events)),
        "pares_consecutivos": int(len(selected_transitions)),
        "mudancas_efetivas": int(selected_transitions["effective_5s"].sum()) if len(selected_transitions) else 0,
        "historico_municipal": selected_municipal.to_dict(orient="records"),
        "referencias_estaduais_disponiveis": int(len(reference)),
        "observacao": "Histórico descritivo; não é previsão individual.",
    }


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    result = build_dossier(root, "0000000", "CONVENIO")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
