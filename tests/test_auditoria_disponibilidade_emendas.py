import unittest

import pandas as pd

from etl_municipal.analitico.auditoria_disponibilidade_emendas import (
    build_coverage_matrix,
    classify_emenda_availability,
)


class AuditoriaDisponibilidadeEmendasTest(unittest.TestCase):
    def test_classifica_a_b_e_c_sem_criar_datas(self):
        emendas = pd.DataFrame(
            {
                "id_emenda": ["a", "b", None],
                "codigo_ibge": ["2500106", "2500205", "2500304"],
                "ano_emenda": [2020, 2020, None],
                "data_disponibilidade": ["2020-01-01", None, None],
                "data_disponibilidade_tipo": ["snapshot", "ausente", "ausente"],
            }
        )
        out = classify_emenda_availability(emendas, data_corte="2020-12-31")
        self.assertEqual(out["classe_elegibilidade"].tolist(), ["A", "B", "C"])
        self.assertTrue(pd.isna(out.loc[1, "data_disponibilidade_comprovada"]))
        self.assertEqual(out.loc[2, "motivo"], "identificador_ano_ou_municipio_inconsistente")

    def test_matriz_separa_execucao_tesouro_de_identificacao_de_emenda(self):
        special = pd.DataFrame(
            {
                "id_emenda": ["e1", "e2"], "codigo_ibge": ["2500106", "2500106"],
                "ano_emenda": [2020, 2021], "data_disponibilidade": [pd.NaT, pd.NaT],
            }
        )
        tesouro = pd.DataFrame(
            {
                "ano": [2020, 2020], "codigo_ibge": ["2500106", "2500106"],
                "id_pagamento": ["ob1", "ob2"], "data_pagamento": pd.to_datetime(["2020-01-01", "2020-02-01"]),
            }
        )
        out = build_coverage_matrix(special, tesouro, years=[2020, 2021])
        self.assertEqual(out.loc[(out.modalidade == "transferegov_especial") & (out.ano == 2020), "emendas_sem_data"].iloc[0], 1)
        self.assertEqual(out.loc[(out.modalidade == "tesouro_pagamentos") & (out.ano == 2020), "registros_com_data"].iloc[0], 2)
        self.assertNotEqual(out.loc[(out.modalidade == "tesouro_pagamentos") & (out.ano == 2020), "registros_com_data"].iloc[0], out.loc[(out.modalidade == "transferegov_especial") & (out.ano == 2020), "emendas_com_data"].iloc[0])


if __name__ == "__main__":
    unittest.main()
