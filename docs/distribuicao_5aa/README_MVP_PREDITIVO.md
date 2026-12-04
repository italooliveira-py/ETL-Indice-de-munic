# MVP preditivo — Inteligência Administrativa 5AA

O MVP 5AA expõe inferência experimental para `CONTRATO DE REPASSE` e
`CONVENIO`, usando o modelo 5Y autenticado. O candidato do MVP é
`M2_RandomForest_log1p_sem_ibge`; M1 permanece disponível para comparação e
reprodução das predições 5X.

O pacote restrito contém os modelos e deve ser executado somente no ambiente
registrado em `metadados/ambiente_execucao.json`. O pacote público contém replay
pré-processado e documentação, mas nenhum `.joblib`.

```python
from servico_inferencia_inteligencia_administrativa_5aa import load_service, prever_instrumento

service = load_service("<raiz-do-pacote-restrito>")
print(prever_instrumento(service, {"modalidade": "CONVENIO", "ano_assinatura": 2022}))
```

O resultado é `EXPERIMENTAL`, não é uma promessa de prazo nem uma validação
prospectiva. Cenários permanecem nulos porque `status_calibracao` é
`NAO_VALIDADO`.
