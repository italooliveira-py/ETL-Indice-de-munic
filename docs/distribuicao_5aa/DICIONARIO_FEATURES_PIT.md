# Dicionário de features PIT — 5AA

| Feature | Tipo | Momento de disponibilidade | Classificação | Uso |
|---|---|---|---|---|
| `modalidade` | categórica | cadastro/assinatura | `DISPONIVEL_NA_ASSINATURA` | M1 e M2 |
| `codigo_ibge` | categórica | cadastro do instrumento | `DISPONIVEL_NA_ASSINATURA` | M1; contexto em M2 |
| `ano_assinatura` | inteira | derivada de `data_assinatura` | `DISPONIVEL_NA_ASSINATURA` | M1 e M2 |

O alvo `duracao_dias` e campos como `primeira_em_execucao`, estado final,
pagamentos e histórico posterior são posteriores à assinatura e não entram no
payload de inferência. O motor rejeita explicitamente campos posteriores.

M1 depende da categoria IBGE presente na matriz de treinamento e rejeita
categorias desconhecidas. M2 não usa IBGE como preditor, mas o campo pode ser
mantido como contexto administrativo.

A auditoria PIT persistida em `auditoria_pit.parquet` é uma cópia versionada da
auditoria 5Y; ela não reescreve a fonte original.
