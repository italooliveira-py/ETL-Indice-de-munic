# Relatório de testes do MVP 5AA

Suítes específicas:

- Serviço autenticado: 6 testes.
- Resultados, reprodução, replay, PIT e demonstração: 5 testes.
- Integração 5Z + 5AA: 3 testes.
- Empacotamento restrito/público: 4 testes.
- Motor 5Y existente com desserialização controlada: 18 testes.

Os testes de empacotamento verificam hash dos modelos, carregamento do pacote
restrito, ausência de `.joblib` na edição pública, checksums, ZIP e
imutabilidade do hash da 5Z. Testes fora dessas suítes podem ter dependências
históricas ausentes e não são usados como evidência exclusiva do MVP.
