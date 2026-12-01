import unittest

import pandas as pd

from etl_municipal.analitico.emendas_temporais import (
    build_emenda_windows,
    build_payment_history,
    normalize_emenda_events,
)


class EmendasTemporaisTest(unittest.TestCase):
    def test_pagamentos_excluem_evento_futuro_e_preservam_censura(self):
        instruments = pd.DataFrame(
            {
                "nr_convenio": ["1", "2"],
                "codigo_ibge": ["2500106", "2500205"],
                "data_assinatura": ["2020-01-01", "2020-12-01"],
                "data_corte": ["2021-12-31", "2021-12-31"],
                "data_maturidade_365": ["2020-12-31", "2021-12-01"],
                "estado_maturidade": ["no_prazo_365", "censurado_365_incompleto"],
                "evento_sem_desembolso_positivo_ate_365d": [False, pd.NA],
                "desfecho_365": [False, pd.NA],
                "modalidade": ["CONVENIO", "CONVENIO"],
            }
        )
        events = pd.DataFrame(
            {
                "nr_convenio": ["1", "1", "2"],
                "id_desembolso": ["a", "b", "c"],
                "codigo_ibge": ["2500106", "2500106", "2500205"],
                "data_evento": pd.to_datetime(["2020-02-01", "2022-01-01", "2022-01-01"]),
                "valor": [10.0, 20.0, 30.0],
            }
        )
        out = build_payment_history(instruments, events)
        row = out[out.nr_convenio == "1"].iloc[0]
        self.assertEqual(row.quantidade_desembolsos_observados, 1)
        self.assertEqual(row.valor_desembolsos_observados, 10.0)
        self.assertEqual(out[out.nr_convenio == "2"].iloc[0].estado_maturidade, "censurado_365_incompleto")
        self.assertTrue(pd.isna(out[out.nr_convenio == "2"].iloc[0].desfecho_365))

    def test_emendas_deduplicam_por_chave_oficial_e_preservam_relacoes(self):
        raw = pd.DataFrame(
            {
                "numero_emenda": ["20200001", "20200001", "20200001", "20210002"],
                "codigo_ibge": ["2500106"] * 4,
                "ano_plano_acao": [2020, 2020, 2020, 2021],
                "data_evento": pd.to_datetime(["2020-02-01", "2020-02-01", "2020-03-01", "2021-02-01"]),
                "tipo_evento": ["plano", "empenho", "pagamento", "plano"],
                "id_plano_acao": ["p1", "p1", "p1", "p2"],
                "id_empenho": [pd.NA, "e1", "e1", pd.NA],
                "id_op_ob": [pd.NA, pd.NA, "o1", pd.NA],
                "valor_empenho": [100.0, 100.0, pd.NA, 200.0],
                "valor_pago": [pd.NA, pd.NA, 50.0, pd.NA],
            }
        )
        out = normalize_emenda_events(raw)
        self.assertEqual(len(out), 2)
        self.assertEqual(out.loc[out.id_emenda == "20200001", "quantidade_pagamentos"].iloc[0], 1)
        self.assertEqual(out.loc[out.id_emenda == "20200001", "valor_pago_observado"].iloc[0], 50.0)

    def test_janelas_de_quatro_anos_sao_distintas_e_temporais(self):
        emendas = pd.DataFrame(
            {
                "id_emenda": ["e2019", "e2020", "e2021", "e2022"],
                "codigo_ibge": ["2500106"] * 4,
                "ano_emenda": [2019, 2020, 2021, 2022],
                "data_disponibilidade": pd.to_datetime(["2019-06-01", "2020-06-01", "2021-06-01", "2022-06-01"]),
            }
        )
        out = build_emenda_windows(emendas, municipalities=["2500106"], years=[2022], data_corte="2022-12-31")
        row = out.iloc[0]
        self.assertEqual(row.quantidade_emendas_janela_t_3, 4)
        self.assertEqual(row.quantidade_emendas_janela_anterior, 3)
        self.assertEqual(row.janela_t_3, "[2019,2022]")
        self.assertEqual(row.janela_anterior, "[2018,2021]")

    def test_emenda_usa_data_de_emissao_quando_data_evento_do_plano_e_nula(self):
        raw = pd.DataFrame(
            {
                "numero_emenda": ["20200001"], "codigo_ibge": ["2500106"], "ano_plano_acao": [2020],
                "data_evento": [pd.NaT], "data_emissao_empenho": [pd.Timestamp("2020-02-01")],
                "tipo_evento": ["plano"], "id_plano_acao": ["p1"], "id_empenho": [pd.NA], "id_op_ob": [pd.NA],
            }
        )
        out = normalize_emenda_events(raw)
        self.assertEqual(out.loc[0, "data_disponibilidade"], pd.Timestamp("2020-02-01"))

    def test_janela_usa_ano_mas_marca_inconclusao_sem_data_de_disponibilidade(self):
        emendas = pd.DataFrame({"id_emenda": ["e2020"], "codigo_ibge": ["2500106"], "ano_emenda": [2020], "data_disponibilidade": [pd.NaT]})
        out = build_emenda_windows(emendas, municipalities=["2500106"], years=[2020], data_corte="2020-12-31")
        self.assertEqual(out.loc[0, "quantidade_emendas_janela_t_3"], 1)
        self.assertFalse(out.loc[0, "sem_vazamento_observado"])


if __name__ == "__main__":
    unittest.main()
