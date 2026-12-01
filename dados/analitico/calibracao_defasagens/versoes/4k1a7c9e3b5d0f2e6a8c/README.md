# Calibração de defasagens — Etapa 4K

Artefatos diagnósticos, sem treinamento e sem alteração do pacote E06. Os lags SICONFI desta versão são lags de `data_status` contra um fim de período derivado da periodicidade; não são lags comprovados de entrega, homologação ou publicação.

Reprodução:

```powershell
$env:PYTHONPATH='src'
python scripts/gerar_calibracao_defasagens_4k.py
```

Fontes oficiais consultadas como referência: [SICONFI API](https://apidatalake.tesouro.gov.br/docs/siconfi/), [SICONFI](https://siconfi.tesouro.gov.br/), [CAPAG](https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios), [TSE Dados Abertos](https://dadosabertos.tse.jus.br/), [PNCP Manual](https://pncp.gov.br/manual/pt-br/latest/), [Portal da Transparência](https://portaldatransparencia.gov.br/download-de-dados/) e [Transferegov](https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados).
