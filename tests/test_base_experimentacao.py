import unittest

import pandas as pd

from src.etl_municipal.analitico.base_experimentacao import (
    build_instrument_base,
    build_municipality_year_base,
    select_capag_point_in_time,
)


class BaseExperimentacaoTest(unittest.TestCase):
    def test_capag_respeita_corte_e_escolhe_uma_publicacao(self):
        capag = pd.DataFrame(
            {
                "codigo_ibge": [1, 1, 1],
                "ano_base": [2020, 2020, 2021],
                "data_disponibilidade": pd.to_datetime(["2021-06-01", "2022-01-01", "2022-06-01"]),
                "capag_classificacao": ["A", "B", "C"],
            }
        )
        result = select_capag_point_in_time(capag, [1], pd.Timestamp("2022-12-31"))
        self.assertEqual(len(result), 2)
        self.assertEqual(result.loc[result["ano_base"].eq(2020), "capag_classificacao"].iloc[0], "B")
        self.assertTrue((result["data_disponibilidade"] <= pd.Timestamp("2022-12-31")).all())

    def test_base_municipio_ano_tem_chave_unica_e_preserva_nulos(self):
        index = pd.DataFrame({"codigo_ibge": [1], "ano": [2020], "indice_vulnerabilidade_fiscal": [None]})
        fiscal = pd.DataFrame({"codigo_ibge": [1], "ano": [2020], "instrumentos_maduros": [2], "taxa_atraso_365_acumulada": [None]})
        result = build_municipality_year_base(index, pd.DataFrame(), fiscal)
        self.assertEqual(result["codigo_ibge"].tolist(), [1])
        self.assertEqual(result["ano"].tolist(), [2020])
        self.assertEqual(result["indice_vulnerabilidade_fiscal"].isna().sum(), 1)
        self.assertEqual(result[["codigo_ibge", "ano"]].duplicated().sum(), 0)

    def test_instrumentos_deduplicam_snapshots_e_separam_censura(self):
        instruments = pd.DataFrame(
            {
                "nr_convenio": ["x", "x", "y"],
                "codigo_ibge": [1, 1, 1],
                "data_assinatura": pd.to_datetime(["2020-01-01", "2020-01-01", "2024-01-01"]),
                "data_maturidade_365": pd.to_datetime(["2021-01-01", "2021-01-01", "2025-01-01"]),
                "desfecho_365": pd.array([True, True, pd.NA], dtype="boolean"),
                "estado_maturidade": ["atrasado_apos_365", "atrasado_apos_365", "censurado_365_incompleto"],
                "modalidade": ["conv", "conv", "conv"],
            }
        )
        result = build_instrument_base(instruments, pd.DataFrame(), pd.DataFrame())
        self.assertEqual(result["nr_convenio"].nunique(), 2)
        self.assertEqual(result["instrumento_censurado"].sum(), 1)
        self.assertEqual(result.loc[result["nr_convenio"].eq("y"), "desfecho_365"].isna().iloc[0], True)


if __name__ == "__main__":
    unittest.main()
