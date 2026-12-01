# Relatório Etapa 5B.1 — Reconciliação de Emendas

## Conclusão

A auditoria não encontrou indicador de emenda temporalmente elegível no treino. O CSV do Tesouro fornece evidência financeira municipal anterior para 1576/3711 instrumentos (42.468337%), mas sem ID de emenda, data de divulgação ou instrumento associado; essa cobertura é apenas parcial e não-PIT.

## Divergência temporal

O manifesto 5B dizia 2020–2024, enquanto o Parquet normalizado contém 2020–2026. A causa comprovada é desatualização/incompletude do manifesto frente ao arquivo efetivo; não foi identificada falha de agrupamento. 2025–2026 foram isolados.

## Território

As 1.684 relações têm `codigo_ibge_beneficiario`, mas não têm campo de localidade de aplicação, favorecido municipal ou instrumento associado (`quantidade_instrumentos=0`). Assim, R1 estrito não foi confirmado: a reclassificação conservadora é R4=1.684, com rótulo auxiliar de beneficiário municipal explícito. R2=R3=0.

## Eventos financeiros

O artefato possui 24662 relações evento–instrumento, 7695 fingerprints únicos disponíveis e 5601 instrumentos distintos. Não há chave documental suficiente para afirmar o número de documentos financeiros únicos. Foram identificadas 15833 linhas posteriores à assinatura (4663 fingerprints); eventos no mesmo dia: 0; anteriores: 0; sem data: 8829. Nenhuma linha foi liberada como preditor PIT.

## Decisão

E3 permanece preservado como retrospectivo. O contrato G2 principal permanece bloqueado; uma sensibilidade financeira municipal é apenas condicionada e não autoriza treinamento. Trilha executada: C, com evidência parcial documentada.

## Resultado obrigatório

**DIVERGÊNCIA 2020–2024 VS. 2025–2026:** manifesto desatualizado/incompleto frente ao Parquet normalizado; causa comprovada pelos valores de `ano_emenda`.

**RELAÇÕES TERRITORIAIS R1/R2/R3/R4:** 0 / 0 / 0 / 1.684; 1.684 relações preservam beneficiário municipal explícito como classe auxiliar.

**EMENDAS ÚNICAS:** 124 IDs distintos; 1.684 relações emenda–município.

**EVENTOS FINANCEIROS ÚNICOS:** 7.695 fingerprints; documentos financeiros oficiais únicos não determináveis no artefato de pagamentos.

**RELAÇÕES EVENTO–INSTRUMENTO:** 24.662 linhas.

**EVENTOS FUTUROS EXCLUÍDOS:** 15833 linhas; 4663 fingerprints.

**EXERCÍCIOS ANTERIORES DISPONÍVEIS:** 2015–2019 no CSV Tesouro; sem elegibilidade de emenda PIT comprovada.

**COBERTURA HISTÓRICA DO TREINAMENTO:** 0 indicadores de emenda PIT elegíveis; suporte financeiro municipal parcial em 1576/3711 (42.468337%).

**CLASSES NO TREINAMENTO COBERTO:** Y=1 1310 / Y=0 266 na sensibilidade parcial; não é coorte elegível.

**INDICADORES TEMPORALMENTE ELEGÍVEIS:** nenhum.

**E3 RETROSPECTIVO:** preservado.

**CONTRATO G2:** bloqueado para PIT; sensibilidade financeira municipal condicionada.

**TESTES:** verificações independentes executadas; `pytest` não executado por ausência no ambiente.

**E06, 4V E 5A PRESERVADOS:** sim.

**PRONTO PARA 5C:** condicionado.

**TRILHA EXECUTADA:** C.

**PRÓXIMA AÇÃO:** não integrar emendas no modelo principal; somente reabrir G2 mediante fonte oficial com ID de emenda, data de divulgação e vínculo instrumento–município verificáveis.
