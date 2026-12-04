# Continuidade da Inteligência Administrativa — Etapa 5AB

Este é o ponto de entrada para uma nova sessão do Codex. O produto é a Inteligência Administrativa: histórico, indicadores, referências estaduais, predições retrospectivas e um MVP experimental sobre instrumentos do Transferegov. Não inclui o módulo fiscal nem classificação GOV/IFES.

## Estado confirmado

- Branch: `feature/transferegov-historico-execucao`.
- 5V: `5v1a9e3b7d5f0c2e6a8b`, 14 Parquets administrativos.
- 5X: `5x1a9e3b7d5f0c2e6a8b`, 5 Parquets preditivos.
- 5Z: `5z_20261204_r2`, 19 Parquets distribuíveis.
- 5Y: `5y1a9e3b7d5f0c2e6a8b`, modelos M1/M2 autenticados.
- 5AA: `5aa_mvp_preditivo_20261204_r7`, M2 experimental e M1 de reprodução 5X.

O repositório GitHub é público; o pacote 5AA restrito não deve ser enviado para ele. Consulte `MAPA_ARTEFATOS_PUBLICADOS.md` para hashes e acesso.

## Código e ambiente

- Consumidor 5Z: `scripts/consumir_inteligencia_administrativa_5z.py`.
- Serviço 5AA: `scripts/servico_inferencia_inteligencia_administrativa_5aa.py`.
- Resultados: `scripts/gerar_resultados_5aa.py`.
- Contratos: `docs/distribuicao_5z/` e `docs/distribuicao_5aa/`.
- Ambiente validado: Python 3.12.10 AMD64, NumPy 2.5.4, pandas 2.3.3, scikit-learn 1.9.1, joblib 1.6.0 e pyarrow 21.0.0.

ARM64 pode executar consultas/replay se as dependências funcionarem, mas não é declarado compatível com desserialização dos modelos sem teste específico.

## Recuperação rápida

```powershell
git clone https://github.com/italooliveira-py/ETL-Indice-de-munic.git
Set-Location ETL-Indice-de-munic
git switch feature/transferegov-historico-execucao
git rev-parse HEAD
```

Obtenha os ZIPs por canal autorizado, confira `MAPA_ARTEFATOS_PUBLICADOS.md` e extraia cada um em diretório separado. Não adicione Parquets grandes ao commit regular.

## Testes e motor

```powershell
python -m unittest tests.test_distribuicao_inteligencia_administrativa_5z -v
python -m unittest tests.test_modelagem_inferencia_inteligencia_administrativa_5y -v
python -m unittest discover -s tests -p 'test_*5aa.py' -v
```

```python
import sys
sys.path.insert(0, r"<raiz-do-pacote-restrito>\motor")
from servico_inferencia_inteligencia_administrativa_5aa import load_service, prever_instrumento
service = load_service(r"<raiz-do-pacote-restrito>")
resultado = prever_instrumento(service, {"modalidade": "CONVENIO", "ano_assinatura": 2022})
```

O replay é pré-calculado, não uma nova inferência. Cenários permanecem nulos e a validação prospectiva permanece indisponível.
