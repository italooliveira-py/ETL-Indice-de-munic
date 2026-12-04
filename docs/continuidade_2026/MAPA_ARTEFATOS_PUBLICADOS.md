# Mapa de artefatos — Etapa 5AB

Repositório de código: [ETL-Indice-de-munic](https://github.com/italooliveira-py/ETL-Indice-de-munic), branch `feature/transferegov-historico-execucao`.

O repositório é público. Portanto, os ZIPs abaixo são referências de artefatos
imutáveis; o pacote restrito não pode ser anexado a uma Release pública.

| Artefato | Tamanho | SHA-256 | Conteúdo | Acesso |
|---|---:|---|---|---|
| `5z_20261204_r2.zip` | 11.520.048 bytes | `a73eba0aa659ba740f5fd5cc2ab56dab3cdd52ba5b603420c11687588ff82402` | 19 Parquets administrativos/preditivos, contratos e consumidor | público/controlado conforme a origem autorizada |
| `5aa_mvp_preditivo_20261204_r7_demo.zip` | 76.273 bytes | `60eb6be5e6e296fc92457fa6ed26912cd8b417787f848b9cff3b7ef45688bfad` | replay, exemplos, contratos, documentação e motor sem `.joblib` | elegível para destino público |
| `5aa_mvp_preditivo_20261204_r7.zip` | 653.544 bytes | `8c7e2d317290925617e403940d906de9196ee1ee3d4c0025e5a547f3493b3bf3` | demo + 2 modelos autenticados e ambiente 5Y | `PUBLICACAO_RESTRITA_PENDENTE` |

## Validação executada

- Os três hashes coincidem com os valores esperados.
- Os três sidecars `.sha256` coincidem com o ZIP correspondente.
- Os checksums internos dos manifestos não têm divergências.
- O 5Z contém 19 Parquets e zero `.joblib`.
- O 5AA demo contém zero `.joblib`.
- O 5AA restrito contém exatamente dois `.joblib`.
- Nenhum ZIP foi sobrescrito ou reconstruído nesta etapa.

## Transferência

Em outra máquina, copie o ZIP por canal autenticado e verifique o hash antes de
extrair. Não use o repositório público como canal para o pacote restrito. A URL
de download deve ser registrada aqui somente depois de existir e ser testada;
nenhuma URL de artefato remoto é inventada neste documento.

Os caminhos locais de referência são:

```text
dados/distribuicao/inteligencia_administrativa/versoes/5z_20261204_r2.zip
dados/distribuicao/inteligencia_administrativa/versoes/5aa_mvp_preditivo_20261204_r7_demo.zip
dados/distribuicao/inteligencia_administrativa/versoes/5aa_mvp_preditivo_20261204_r7.zip
```
