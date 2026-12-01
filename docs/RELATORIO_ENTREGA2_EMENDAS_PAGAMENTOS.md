# Entrega 2 — Emendas e histórico de pagamentos

## A. Resumo executivo

Foi criado um namespace aditivo a partir da versão temporal `95534890b62018db9922`, sem alterar essa versão, a CAPAG ou o Índice Fiscal.

Versão final: `dados/analitico/execucao_emendas/versoes/d545c0e8c00c957e2763/`.

O histórico de pagamentos foi calculado em nível instrumento-ano, respeitando o `data_corte` de cada fotografia. As emendas especiais foram consolidadas pela chave oficial `numero_emenda`, mantendo a cadeia plano–empenho–pagamento.

## B. Fontes e cobertura

- Pagamentos federais: `eventos_financeiros.parquet`, fonte `Transferegov:eventos_financeiros`.
- Instrumentos e maturidade: `instrumentos.parquet`, versão temporal `955348...`.
- Emendas: `especiais.parquet`, fonte `Transferegov:especiais`.
- Período: 2020–2024, 223 municípios da Paraíba.
- Instrumentos instrumento-ano: 24.662.
- Instrumentos maduros: 22.772.
- Relações emenda–município beneficiário: 1.684.
- Emendas oficiais distintas: 124.
- Linhas município-ano de cobertura: 1.115.

As emendas discricionárias possuem flags por instrumento/proposta (`origem_emenda`, `emenda_individual`, `emenda_impositiva`), mas não uma chave oficial estável no artefato temporal. Elas não foram contadas como novas emendas.

## C. Histórico de pagamentos

| Ano | Instrumentos | Maduros | Censurados | Desembolsos observados | Taxa histórica de atraso |
|---|---:|---:|---:|---:|---:|
| 2020 | 3.995 | 3.711 | 284 | 5.535 | 0,7653 |
| 2021 | 4.734 | 3.995 | 739 | 6.062 | 0,7775 |
| 2022 | 4.973 | 4.734 | 239 | 6.673 | 0,8016 |
| 2023 | 5.359 | 4.973 | 386 | 7.420 | 0,8055 |
| 2024 | 5.601 | 5.359 | 242 | 8.225 | 0,8052 |

A taxa usa somente instrumentos maduros. Censurados permanecem fora do denominador maduro e o desfecho futuro permanece separado das variáveis explicativas. Ausência de desembolso observado não foi convertida em atraso sem maturidade.

## D. Emendas parlamentares

O artefato `emendas_eventos_normalizados.parquet` tem 1.684 relações verificáveis emenda–município e 124 identificadores de emenda distintos. A deduplicação não conta proposta, empenho ou pagamento como nova emenda.

Foram produzidas as duas janelas configuráveis:

- `[t-3,t]`: quatro anos-calendário incluindo o ano de referência;
- `[t-4,t-1]`: quatro exercícios anteriores completos.

As janelas possuem contagens positivas em 668 e 446 linhas município-ano, respectivamente. Porém, nenhuma das 1.684 relações tem data exata de disponibilidade preenchida no recurso temporal. As contagens usam o ano da emenda, mas são marcadas como `parcial_data_disponibilidade_emenda_ausente`; não estão liberadas como variáveis point-in-time.

## E. Validação temporal

Testes comprovam:

- eventos de pagamento posteriores ao corte não entram nas contagens;
- maturidade e censura são preservadas;
- denominadores maduros são separados dos censurados;
- identificadores de desembolso e emenda são deduplicados;
- município beneficiário e executor são campos distintos;
- não há duplicidade na base de janelas;
- ausência de data de disponibilidade de emenda é explicitamente marcada.

Para pagamentos, o vazamento temporal observado foi zero. Para emendas, a conclusão é inconclusiva em 1.110 das 1.115 linhas de cobertura por falta da data efetiva da fonte.

## F. Bases geradas

- `pagamentos_historicos.parquet`: 24.662 linhas.
- `instrumentos_maduros.parquet`: 22.772 linhas.
- `emendas_eventos_normalizados.parquet`: 1.684 linhas.
- `emendas_janela_4anos.parquet`: 1.115 linhas.
- `cobertura_execucao.parquet`: 1.115 linhas.
- `dicionario_variaveis.csv`.
- `manifesto.json` com schemas, cortes, fontes, cardinalidades e hashes.

Todos os hashes registrados no manifesto foram verificados.

## G. Testes

- Testes novos da Entrega 2: 5/5 aprovados.
- Regressões temporais existentes: 19/19 aprovadas na auditoria anterior; devem ser rerodadas no fechamento desta entrega.
- A suíte completa mantém os 16 erros históricos/ambientais da E05, sem evidência de regressão causada por esta entrega.

## H. Pendências

- P0: nenhuma pendência estrutural para pagamentos.
- P1: obter data efetiva de disponibilidade/publicação das emendas antes de qualquer uso point-in-time.
- P1: reconciliar os 16 erros da suíte E05 e o ambiente binário do scikit-learn.
- P2: incorporar fontes oficiais complementares do Tesouro para melhorar valores e disponibilidade das emendas.
- P2: integrar CAPAG/SICONFI somente na Entrega 3, após aprovação.

## I. Prontidão para a Entrega 3

Pagamentos históricos podem ser associados descritivamente à base município-ano e instrumento-ano. Emendas podem ser associadas descritivamente, mas suas janelas não estão prontas para estimação point-in-time enquanto faltar a data efetiva de disponibilidade.

Não houve seleção de modelo, treinamento, alteração do aplicativo ou integração fiscal nesta entrega.
