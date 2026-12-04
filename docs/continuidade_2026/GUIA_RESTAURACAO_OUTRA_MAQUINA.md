# Guia de restauração em outra máquina

## Código

Clone `https://github.com/italooliveira-py/ETL-Indice-de-munic.git`, entre no diretório, execute `git fetch origin`, selecione `feature/transferegov-historico-execucao` e confira `git rev-parse HEAD`. Compare o commit com o relatório de publicação. Não use `reset`, `clean` ou force push para resolver divergências.

## Artefatos

Copie os ZIPs por canal autorizado. Os nomes, tamanhos e hashes estão em `MAPA_ARTEFATOS_PUBLICADOS.md`. Em PowerShell, execute `Get-FileHash .\5z_20261204_r2.zip -Algorithm SHA256` e os mesmos comandos para os dois ZIPs 5AA; depois use `Expand-Archive` em diretórios separados. O ZIP restrito só pode ser extraído por identidade autorizada e não deve ser copiado para o repositório público.

## Ambiente e testes

O ambiente validado é Python 3.12.10 AMD64, NumPy 2.5.4, pandas 2.3.3, scikit-learn 1.9.1, joblib 1.6.0 e pyarrow 21.0.0. ARM64 pode executar demo/replay se as dependências funcionarem; a desserialização dos modelos exige teste específico.

Execute `python -m unittest tests.test_distribuicao_inteligencia_administrativa_5z -v`, `python -m unittest tests.test_modelagem_inferencia_inteligencia_administrativa_5y -v` e `python -m unittest discover -s tests -p 'test_*5aa.py' -v`.

Leia primeiro `CONTINUIDADE_INTELIGENCIA_ADMINISTRATIVA_5AB.md`, depois os contratos 5Z/5AA e os planos em `docs/superpowers/plans/`. Não refaça 5V/5X/5Y nem reconstrua ZIPs com o mesmo identificador.
