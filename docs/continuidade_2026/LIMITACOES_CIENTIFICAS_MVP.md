# Limitações científicas do MVP

- O alvo é duração até a primeira observação `EM_EXECUCAO`, condicionado à população histórica elegível; não é risco geral do município.
- A reprodução M1 valida tecnicamente a cadeia 5X, não a qualidade prospectiva.
- M2 foi selecionado no experimento 5Y, mas não possui superioridade estatística comprovada sobre M1.
- Validação: 947 observações, MAE 168,43 dias. Teste reutilizado: 595 observações, MAE 225,48 dias; não é validação independente.
- Cenários e intervalos não estão calibrados; retornam `null` e `NAO_VALIDADO`.
- Validação prospectiva independente: `VALIDACAO_PROSPECTIVA_NAO_DISPONIVEL`.
- Replay retrospectivo não é previsão de novo instrumento, data garantida ou decisão operacional.
- `.joblib` exige hashes, ambiente e autorização de acesso.
- Não inferir classificação GOV/IFES e não misturar o módulo fiscal com este produto.
