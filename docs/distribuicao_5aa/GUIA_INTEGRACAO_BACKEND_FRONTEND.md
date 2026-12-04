# Guia de integração backend/frontend — 5AA

O frontend envia JSON ao backend. O navegador não carrega `.joblib`.

```python
from scripts.servico_inferencia_inteligencia_administrativa_5aa import load_service, prever_instrumento

service = load_service("<pacote-restrito-5aa>")
resposta = prever_instrumento(service, {
    "id_instrumento": "demo-1",
    "modalidade": "CONVENIO",
    "ano_assinatura": 2022,
    "codigo_ibge": "2507507"
})
```

Para lote, use `prever_lote(service, payloads)`. Cada item retorna seu próprio
status; um payload inválido não interrompe os demais.

O backend deve exibir `status=EXPERIMENTAL`, a versão do modelo, o alvo e as
limitações. `dias_estimados` não é uma data garantida. Os três cenários devem
permanecer nulos quando `status_calibracao=NAO_VALIDADO`.

O dossiê deve manter separados `predicao_retrospectiva`, `replay_temporal_5aa`,
`inferencia_experimental_5aa` e `previsao_operacional`.
