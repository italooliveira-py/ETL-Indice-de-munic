# Reprodução do ambiente

## Ambiente observado

- Python: 3.12.10 x64.
- Lock principal de validação: `requirements-e05-lock.txt`.
- Versões relevantes fixadas: pandas 2.3.3, numpy 2.5.4, pyarrow 21.0.0, scikit-learn 1.9.1 e joblib 1.6.0.
- O ambiente global não deve ser alterado automaticamente.

## Preparação em outra máquina

Use um ambiente virtual fora do controle do Git e instale o lock somente após revisar compatibilidade local:

```powershell
py -3.12 -m venv .venv-continuidade
.\.venv-continuidade\Scripts\python.exe -m pip install -r requirements-e05-lock.txt
```

Esta documentação não executa instalação. Em Windows ARM64, prefira Python x64 quando as distribuições das dependências exigirem essa arquitetura.

## Verificações sem novas coletas

```powershell
python dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/verify_package.py
python -m unittest tests.test_catalogo_estados_transicoes_5s -v
python -m unittest tests.test_auditoria_viabilidade_teae_5t -v
```

Os testes que dependem de fontes locais grandes só são reproduzíveis depois que os arquivos de entrada forem recuperados conforme seus manifestos. Nenhum teste deve fazer download ou treinamento implicitamente.
