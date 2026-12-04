# Guia de demonstração 5AA

1. Use a edição backend restrita para habilitar inferência nova.
2. Carregue `motor/servico_inferencia_inteligencia_administrativa_5aa.py`.
3. Envie um payload com modalidade e ano da assinatura; inclua IBGE quando
   selecionar M1.
4. Mostre `resultados/demonstracao_entradas_resultados.json`, distinguindo
   entradas históricas de casos sintéticos de contrato.
5. Consulte `resultados/replay_temporal_5aa.parquet` para comparar previsão,
   valor observado e erro sem chamá-lo de validação prospectiva.
6. Monte o dossiê com `gerar_dossie_com_previsao`; mantenha os quatro blocos
   sem combinar retrospectiva e inferência nova.

Uma entrada `TERMO DE COMPROMISSO`, campo posterior à assinatura ou categoria
IBGE desconhecida deve produzir erro explícito. A demonstração não deve gerar
cenários enquanto `status_calibracao=NAO_VALIDADO`.
