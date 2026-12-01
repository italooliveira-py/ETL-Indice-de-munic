import unittest

import numpy as np
import pandas as pd

from etl_municipal.analitico.capag_historica import (
    normalize_capag_municipios,
    select_historical_publication,
)
from etl_municipal.analitico.fiscal_experimental import (
    compare_fiscal_capag,
    derive_fiscal_candidates,
)


class Entrega1CapagFiscalTest(unittest.TestCase):
    def test_seleciona_somente_publicacao_disponivel_ate_corte(self):
        frame = pd.DataFrame(
            {
                "codigo_ibge": [2500001, 2500001, 2500001],
                "ano_base": [2022, 2022, 2022],
                "data_disponibilidade": ["2023-05-01", "2023-10-01", None],
                "data_publicacao": ["2023-05-01"] * 3,
                "tipo_publicacao": ["oficial", "revisao", "oficial"],
                "capag_classificacao": ["B", "C", "A"],
            }
        )
        out = select_historical_publication(frame, data_corte="2023-06-30")
        self.assertEqual(len(out), 1)
        self.assertEqual(out.iloc[0]["tipo_publicacao"], "oficial")

    def test_normaliza_municipio_preserva_categoria_e_metadados(self):
        frame = pd.DataFrame(
            {
                "Código IBGE": [2500001],
                "Município": ["Água Branca"],
                "CAPAG": ["B"],
                "Endividamento": ["A"],
                "ano_base": [2022],
            }
        )
        out = normalize_capag_municipios(
            frame,
            metadata={
                "ano_publicacao": 2023,
                "data_publicacao": "2023-05-01",
                "data_disponibilidade": "2023-05-02",
                "recurso_url": "https://example.test/capag.xlsx",
                "sha256_original": "a" * 64,
                "metodologia": "portaria-exemplo",
                "tipo_publicacao": "oficial",
            },
        )
        self.assertEqual(out.loc[0, "codigo_ibge"], "2500001")
        self.assertEqual(out.loc[0, "capag_classificacao"], "B")
        self.assertEqual(out.loc[0, "endividamento_classificacao"], "A")
        self.assertEqual(out.loc[0, "metodologia"], "portaria-exemplo")

    def test_componentes_distinguem_divida_bruta_liquida_e_rcl_sem_zero(self):
        frame = pd.DataFrame(
            {
                "receita_corrente_liquida": [100.0, 0.0],
                "divida_consolidada_bruta": [40.0, 20.0],
                "divida_consolidada_liquida": [10.0, 5.0],
                "disponibilidades": [20.0, np.nan],
                "restos_a_pagar": [5.0, 2.0],
                "receita_corrente": [100.0, 100.0],
                "despesa_corrente": [80.0, 110.0],
            }
        )
        out = derive_fiscal_candidates(frame)
        self.assertEqual(out.loc[0, "divida_bruta_sobre_rcl"], 0.4)
        self.assertEqual(out.loc[0, "divida_liquida_sobre_rcl"], 0.1)
        self.assertTrue(pd.isna(out.loc[1, "divida_bruta_sobre_rcl"]))
        self.assertTrue(pd.isna(out.loc[1, "liquidez_imediata_proxy"]))
        self.assertEqual(out.loc[1, "poupanca_corrente_proxy"], -0.1)

    def test_comparacao_nao_substitui_indice_nem_numera_capag(self):
        fiscal = pd.DataFrame(
            {
                "codigo_ibge": ["2500001"],
                "ano": [2022],
                "indice_vulnerabilidade_fiscal": [55.0],
                "divida_bruta_sobre_rcl": [0.4],
            }
        )
        capag = pd.DataFrame(
            {
                "codigo_ibge": ["2500001"],
                "ano_base": [2022],
                "capag_classificacao": ["B"],
            }
        )
        out = compare_fiscal_capag(fiscal, capag)
        self.assertEqual(out.loc[0, "capag_classificacao"], "B")
        self.assertNotIn("capag_score", out.columns)
        self.assertEqual(out.loc[0, "indice_vulnerabilidade_fiscal"], 55.0)


if __name__ == "__main__":
    unittest.main()
