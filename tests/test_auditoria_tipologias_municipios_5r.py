from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from auditar_tipologias_municipios_5r import (  # noqa: E402
    audit_contractual_fields,
    audit_modalities,
    audit_municipal_profiles,
    audit_temporal_history,
    audit_typologies,
    build_5r,
    load_sources,
    validate_partition_identity,
)


class TestAuditoriaTipologiasMunicipios5R(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = load_sources()

    def test_preserves_source_and_model_populations(self) -> None:
        self.assertEqual(len(self.data["original"]), 5601)
        self.assertEqual(len(self.data["main_5p"]), 4242)
        self.assertEqual(len(self.data["train_5p"]), 2700)
        self.assertEqual(len(self.data["validation_5p"]), 947)
        self.assertEqual(len(self.data["test_5p"]), 595)

    def test_instrument_ids_are_unique_and_partitions_do_not_overlap(self) -> None:
        original_ids = self.data["original"]["nr_convenio"].astype(str)
        self.assertEqual(original_ids.nunique(), 5601)
        partitions = [set(self.data[name]["nr_convenio"].astype(str)) for name in ("train_5p", "validation_5p", "test_5p")]
        self.assertEqual(len(set.union(*partitions)), 4242)
        self.assertEqual(len(partitions[0] & partitions[1]), 0)
        self.assertEqual(len(partitions[0] & partitions[2]), 0)
        self.assertEqual(len(partitions[1] & partitions[2]), 0)

    def test_source_provenance_reconciles_e06_5p_and_5q(self) -> None:
        provenance = self.data["source_provenance"]
        self.assertTrue(provenance["e06_ids_equal_5p_original"])
        self.assertTrue(provenance["q5_validation_ids_equal_5p"])
        self.assertTrue(provenance["q5_test_ids_equal_5p"])
        self.assertEqual(provenance["q5_manifest_population"], 4242)

    def test_partition_identity_rejects_wrong_ids_with_same_cardinality(self) -> None:
        main_ids = {"a", "b", "c", "d"}
        partitions = [{"a", "b"}, {"c"}, {"x"}]
        with self.assertRaises(ValueError):
            validate_partition_identity(main_ids, partitions)

    def test_modalities_and_type_alias_are_audited_without_duplication(self) -> None:
        result = audit_modalities(self.data)
        inventory = result["inventory"]
        self.assertEqual(set(inventory["modalidade"]), {"CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"})
        self.assertEqual(int(inventory["n_original"].sum()), 5601)
        relation = result["modalidade_tipo"]
        self.assertEqual(relation.loc[0, "tipo_field_present"], False)
        self.assertTrue(relation.loc[0, "alias_of_modalidade"])
        durations = result["durations"]
        self.assertIn("median", durations.columns)
        self.assertEqual(int(durations["n"].sum()), 4242)

    def test_missing_object_evidence_is_classified_as_t9_reproducibly(self) -> None:
        first = audit_typologies(self.data)
        second = audit_typologies(self.data)
        self.assertEqual(first["object_fields"]["n_fields"].sum(), 0)
        self.assertEqual(set(first["classifications"]["tipologia"]), {"T9 — Indeterminado"})
        self.assertEqual(first["classifications"].to_csv(index=False), second["classifications"].to_csv(index=False))
        self.assertEqual(set(first["pit"]["classificacao_PIT"]), {"PIT-E"})

    def test_explicit_object_text_uses_deterministic_taxonomy_and_reaches_municipal_coverage(self) -> None:
        synthetic = {name: frame.copy() for name, frame in self.data.items() if hasattr(frame, "copy")}
        synthetic["original"]["objeto"] = "pavimentação de estrada"
        synthetic["original"].loc[synthetic["original"].index[0], "objeto"] = "capacitação profissional"
        typologies = audit_typologies(synthetic)
        self.assertIn("T1 — Obras e infraestrutura", set(typologies["classifications"]["tipologia"]))
        self.assertIn("T3 — Capacitação, treinamento e formação", set(typologies["classifications"]["tipologia"]))
        municipal = audit_municipal_profiles(synthetic, typologies)
        self.assertIn("T1 — Obras e infraestrutura", set(municipal["coverage"]["tipologia"]))

    def test_municipal_profiles_cover_all_223_municipalities(self) -> None:
        typologies = audit_typologies(self.data)
        result = audit_municipal_profiles(self.data, typologies)
        profiles = result["profiles"]
        self.assertEqual(len(profiles), 223)
        self.assertEqual(profiles["codigo_ibge"].nunique(), 223)
        self.assertEqual(int(profiles["n_original"].sum()), 5601)
        self.assertTrue(set(profiles["faixa_densidade"]).issubset({"1", "2-4", "5-9", "10-19", "20+"}))

    def test_temporal_history_is_strictly_prior_and_not_declared_pit(self) -> None:
        result = audit_temporal_history(self.data)
        history = result["history"]
        self.assertEqual(len(history), 4242)
        self.assertEqual(history["nr_convenio"].nunique(), 4242)
        self.assertTrue((history["n_anteriores_por_ocorrencia"] >= 0).all())
        self.assertTrue((history["n_transicoes_anteriores_por_ocorrencia"] <= history["n_anteriores_por_ocorrencia"]).all())
        self.assertFalse(history["disponibilidade_PIT_comprovada"].any())

    def test_contractual_fields_separate_coverage_from_pit(self) -> None:
        fields = audit_contractual_fields(self.data)
        self.assertEqual(set(fields["variavel"]), {"concedente", "valor_global_assinatura", "data_fim_vigencia_original"})
        self.assertTrue((fields["cobertura"] > 0).all())
        self.assertTrue((fields["disponibilidade_PIT_comprovada"] == False).all())

    def test_build_emits_required_namespace_and_gates_without_training(self) -> None:
        result = build_5r()
        self.assertEqual(result["population_original"], 5601)
        self.assertEqual(result["population_5p_main"], 4242)
        self.assertFalse(result["training_executed"])
        package = ROOT / "dados/analitico/auditoria_tipologias_municipios_5r/versoes/5r1a9e3b7d5f0c2e6a8b"
        required = {
            "inventario_modalidades.csv", "modalidade_tipo_instrumento.csv", "duracoes_por_modalidade.csv", "importancia_modalidade_5q.csv",
            "inventario_campos_objeto.csv", "taxonomia_projetos_candidata.csv", "classificacao_tipologias.csv", "auditoria_ambiguidade_tipologias.csv", "matriz_pit_tipologias.csv",
            "perfil_historico_municipios.csv", "cobertura_municipio_modalidade_tipo.csv", "historico_disponivel_na_assinatura.csv",
            "auditoria_concedentes.csv", "auditoria_valores_vigencia.csv", "matriz_viabilidade_segmentacao.csv", "matriz_gates_5r.csv",
            "RELATORIO_ETAPA5R_TIPOLOGIAS_MUNICIPIOS.md", "PARECER_CIENTIFICO_POS_5R.md", "RESUMO_EXECUTIVO_INNOVATIS.md", "CHECKPOINT_CONTINUIDADE_ETAPA5R.md", "README.md", "manifesto.json", "checksums.sha256",
        }
        self.assertTrue(required.issubset({path.name for path in package.iterdir()}))
        self.assertEqual(set(result["gates"]), {"R1", "R2", "R3", "R4", "R5"})
        manifest = json.loads((package / "manifesto.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["training_executed"])
        self.assertEqual(manifest["decision_final"], "Caminho B")
        self.assertFalse(manifest["git_operations"])
        self.assertTrue(all(value["checksums_exists"] and not value["mismatches"] for value in manifest["source_integrity"].values()))
        report = (package / "RELATORIO_ETAPA5R_TIPOLOGIAS_MUNICIPIOS.md").read_text(encoding="utf-8")
        for heading in ("INSTRUMENTOS ORIGINAIS", "MODALIDADES IDENTIFICADAS", "TIPOLOGIAS PIT-A", "MUNICIPIOS COM HISTORICO RELEVANTE", "VIABILIDADE M1", "GATE R5", "DECISAO FINAL"):
            self.assertIn(heading, report)


if __name__ == "__main__":
    unittest.main()
