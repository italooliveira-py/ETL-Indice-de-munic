# RELATÓRIO ETAPA 5S — ESTADOS E TRANSIÇÕES

## Fontes e população

- Fonte primária: `event_log_populacional.parquet` da 5L.
- Referência independente: `transicoes_observadas.parquet` da 5L.
- Qualificação semântica: inventário, dicionário e fases da 5M.
- Contexto temporal: auditorias da 5N, sem projetar seus campos como semântica dos estados.
- Instrumentos: **5601**.
- Municípios: **223**.
- Registros de eventos: **154567**.
- Estados: **29**.
- Modalidades preservadas: CONTRATO DE REPASSE, CONVENIO, TERMO DE COMPROMISSO.

## Reconstrução

Foram agrupados registros por instrumento e data. Estados distintos na mesma data foram mantidos como ambíguos. `source_row` foi preservado apenas para rastreabilidade. Repetições não contam como mudanças. Uma mudança efetiva exige estados distintos em datas estritamente crescentes, sem grupo ambíguo intermediário.

| Classe | Quantidade |
|---|---:|
| Pares consecutivos na referência 5L | 148966 |
| Empates entre estados distintos na referência 5L | 35018 |
| Empates entre estados distintos reconstruídos | 35018 |
| Repetições do mesmo estado na mesma data | 14473 |
| Repetições entre datas | 24381 |
| Mudanças efetivas | 36300 |
| Ambíguos adjacentes a grupo ambíguo | 38794 |
| Inconsistentes | 0 |

## Catálogo completo dos estados

| codigo_estado | nome_original | significado_documentado | status_semantico | n_registros | n_instrumentos | n_transicoes_efetivas_entrada | n_transicoes_efetivas_saida |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | AGUARDANDO_PRESTACAO_CONTAS | aguardando prestacao de contas | S-A | 7473 | 3850 | 4934 | 4376 |
| S02 | ASSINADA | instrumento assinado; usado como evidencia historica, nao como data final isolada | S-A | 9569 | 5595 | 4167 | 5182 |
| S03 | ASSINATURA_PENDENTE_REGISTRO_TV_SIAFI | sem significado comprovado nos documentos consultados | S-D | 555 | 332 | 109 | 136 |
| S04 | CONVENIO_ANULADO | convenio anulado; situacao terminal/exception | S-B | 1047 | 871 | 817 | 139 |
| S05 | CONVENIO_RESCINDIDO | convenio rescindido; situacao terminal/exception | S-B | 80 | 57 | 57 | 4 |
| S06 | EM_EXECUCAO | instrumento em execucao | S-A | 24179 | 4706 | 5821 | 5118 |
| S07 | INADIMPLENTE | instrumento inadimplente | S-A | 120 | 106 | 87 | 85 |
| S08 | PLANO_TRABALHO_APROVADO | plano de trabalho aprovado | S-A | 15565 | 5595 | 2847 | 4060 |
| S09 | PLANO_TRABALHO_COMPLEMENTADO_EM_ANALISE | plano de trabalho complementado em analise | S-B | 2763 | 1721 | 270 | 327 |
| S10 | PLANO_TRABALHO_COMPLEMENTADO_ENVIADO_ANALISE | plano de trabalho complementado enviado para analise | S-B | 2939 | 1682 | 613 | 238 |
| S11 | PLANO_TRABALHO_EM_ANALISE | plano de trabalho em analise | S-B | 11035 | 3809 | 549 | 2464 |
| S12 | PLANO_TRABALHO_EM_COMPLEMENTACAO | plano de trabalho em complementacao | S-B | 3882 | 2095 | 880 | 877 |
| S13 | PRESTACAO_CONTAS_APROVADA | prestacao de contas aprovada | S-B | 3396 | 2931 | 989 | 906 |
| S14 | PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS | prestacao de contas aprovada com ressalvas | S-B | 549 | 505 | 116 | 84 |
| S15 | PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE | prestacao de contas comprovada em analise | S-A | 3223 | 2686 | 858 | 914 |
| S16 | PRESTACAO_CONTAS_CONCLUIDA | prestacao de contas concluida | S-B | 3660 | 2696 | 975 | 233 |
| S17 | PRESTACAO_CONTAS_EM_ANALISE | prestacao de contas em analise | S-A | 6313 | 3527 | 2004 | 1167 |
| S18 | PRESTACAO_CONTAS_EM_COMPLEMENTACAO | prestacao de contas em complementacao | S-A | 2220 | 1404 | 352 | 324 |
| S19 | PRESTACAO_CONTAS_ENVIADA_ANALISE | prestacao de contas enviada para analise | S-A | 5248 | 3632 | 3072 | 1932 |
| S20 | PRESTACAO_CONTAS_REJEITADA | prestacao de contas rejeitada | S-B | 280 | 134 | 69 | 11 |
| S21 | PROPOSTA_APROVADA_AGUARDANDO_PLANO_TRABALHO | proposta aprovada aguardando plano de trabalho | S-B | 1 | 1 | 1 | 0 |
| S22 | PROPOSTA_CADASTRADA | proposta cadastrada; interpretacao sustentada por manual, sem prova de timestamp de cadastro | S-B | 8203 | 5529 | 654 | 2314 |
| S23 | PROPOSTA_COMPLEMENTADA_EM_ANALISE | proposta complementada em analise | S-B | 8113 | 3770 | 929 | 1139 |
| S24 | PROPOSTA_COMPLEMENTADA_ENVIADA_ANALISE | proposta complementada enviada para analise | S-B | 8316 | 3790 | 895 | 1061 |
| S25 | PROPOSTA_EM_ANALISE | proposta em analise | S-B | 7958 | 5392 | 992 | 1203 |
| S26 | PROPOSTA_EM_COMPLEMENTACAO | proposta em complementacao | S-B | 9079 | 4114 | 1070 | 1331 |
| S27 | PROPOSTA_ENVIADA_ANALISE | proposta enviada para analise do concedente | S-A | 8329 | 5249 | 2071 | 613 |
| S28 | PROPOSTA_REJEITADA_IMPEDIMENTO_TECNICO | proposta rejeitada por impedimento tecnico | S-B | 99 | 96 | 29 | 11 |
| S29 | PROPOSTA_REPROVADA | proposta reprovada; evento terminal pre-celebracao | S-B | 373 | 365 | 73 | 51 |

As denominações acima são as 29 denominações originais observadas. A coluna `significado_documentado` reproduz a evidência disponível da 5M ou indica que ela não foi localizada; nenhuma semântica foi inferida pelo script.

## Durações

As durações completas representam dias corridos entre grupos não ambíguos de estados distintos. O pacote separa `sem_saida_observada`, `interrompido_ambiguidade`, `interrompido_data_invalida` e linhas de participação em grupo ambíguo. Nenhum valor ausente foi convertido em zero. A duração não constitui automaticamente espera, inatividade ou impedimento.

| state_description | n_intervalos_completos | duracao_media_dias | duracao_mediana_dias | duracao_desvio_padrao_dias | duracao_p25_dias | duracao_p75_dias | duracao_p10_dias | duracao_p90_dias | duracao_minima_dias | duracao_maxima_dias | n_entradas_repetidas | n_reentradas | n_sem_saida_observada | n_interrompidos_ambiguidade | n_interrompidos_data_invalida | n_ambiguous | n_nao_positivos | unidade | interpretacao |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AGUARDANDO_PRESTACAO_CONTAS | 4376 | 220.3896252285192 | 105.5 | 315.11569383377196 | 21.0 | 308.25 | 9.0 | 574.0 | 1.0 | 4344.0 | 1953 | 1315 | 142 | 753 | 0 | 142 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| ASSINADA | 5182 | 531.5872250096488 | 486.0 | 362.3563818621385 | 277.0 | 717.75 | 121.0 | 969.7000000000016 | 1.0 | 3287.0 | 2185 | 280 | 16 | 505 | 0 | 1167 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| ASSINATURA_PENDENTE_REGISTRO_TV_SIAFI | 136 | 11.286764705882353 | 2.0 | 24.464610294520227 | 1.0 | 9.0 | 1.0 | 28.0 | 1.0 | 170.0 | 103 | 0 | 1 | 23 | 0 | 202 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| CONVENIO_ANULADO | 139 | 615.7625899280575 | 313.0 | 794.6229493500823 | 126.5 | 679.5 | 48.0 | 1457.8000000000004 | 1.0 | 3392.0 | 129 | 32 | 651 | 68 | 0 | 58 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| CONVENIO_RESCINDIDO | 4 | 795.75 | 803.0 | 372.74868656151335 | 517.0 | 1081.75 | 450.4 | 1135.3 | 406.0 | 1171.0 | 21 | 1 | 53 | 1 | 0 | 1 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| EM_EXECUCAO | 5118 | 626.3358733880422 | 516.0 | 475.6005199016403 | 283.0 | 854.75 | 121.70000000000005 | 1257.0 | 1.0 | 3648.0 | 16930 | 1537 | 862 | 580 | 0 | 76 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| INADIMPLENTE | 85 | 259.08235294117645 | 90.0 | 462.4802753004898 | 36.0 | 258.0 | 17.0 | 639.4000000000007 | 1.0 | 3346.0 | 3 | 3 | 3 | 19 | 0 | 9 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PLANO_TRABALHO_APROVADO | 4060 | 72.8051724137931 | 41.0 | 136.1117579988161 | 17.0 | 88.0 | 6.0 | 153.0 | 1.0 | 2778.0 | 5713 | 231 | 5 | 756 | 0 | 3483 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PLANO_TRABALHO_COMPLEMENTADO_EM_ANALISE | 327 | 37.477064220183486 | 10.0 | 111.70166744120773 | 4.0 | 26.5 | 1.0 | 78.40000000000003 | 1.0 | 1246.0 | 73 | 39 | 1 | 61 | 0 | 2133 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PLANO_TRABALHO_COMPLEMENTADO_ENVIADO_ANALISE | 238 | 28.180672268907564 | 6.0 | 138.04801389237923 | 2.0 | 20.75 | 1.0 | 56.0 | 1.0 | 2041.0 | 245 | 50 | 1 | 685 | 0 | 1542 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PLANO_TRABALHO_EM_ANALISE | 2464 | 20.13798701298701 | 7.0 | 38.646524170447684 | 4.0 | 16.0 | 1.0 | 41.0 | 1.0 | 563.0 | 2780 | 36 | 2 | 521 | 0 | 3652 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PLANO_TRABALHO_EM_COMPLEMENTACAO | 877 | 12.152793614595211 | 4.0 | 27.573139054590698 | 2.0 | 11.0 | 1.0 | 30.0 | 1.0 | 353.0 | 319 | 92 | 0 | 414 | 0 | 2014 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_APROVADA | 906 | 141.67991169977924 | 28.0 | 363.61790578596236 | 13.0 | 78.0 | 4.0 | 276.0 | 1.0 | 3020.0 | 55 | 40 | 214 | 39 | 0 | 2144 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS | 84 | 461.9166666666667 | 41.5 | 667.2441472265095 | 16.75 | 747.25 | 4.300000000000001 | 1580.6000000000001 | 1.0 | 2481.0 | 6 | 1 | 34 | 11 | 0 | 407 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE | 914 | 127.18490153172867 | 3.0 | 308.3503749402364 | 1.0 | 56.0 | 1.0 | 438.0 | 1.0 | 2367.0 | 182 | 71 | 62 | 115 | 0 | 1906 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_CONCLUIDA | 233 | 394.10729613733906 | 281.0 | 385.23274602547747 | 77.0 | 612.0 | 14.200000000000003 | 940.4000000000004 | 1.0 | 1729.0 | 708 | 44 | 2314 | 69 | 0 | 332 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_EM_ANALISE | 1167 | 133.76263924592973 | 12.0 | 405.2752693597359 | 4.0 | 42.0 | 1.0 | 333.2000000000012 | 1.0 | 4264.0 | 219 | 235 | 118 | 1282 | 0 | 3120 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_EM_COMPLEMENTACAO | 324 | 91.67592592592592 | 23.0 | 226.905000321647 | 6.0 | 71.0 | 2.0 | 209.79999999999973 | 1.0 | 2495.0 | 37 | 74 | 25 | 97 | 0 | 1666 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_ENVIADA_ANALISE | 1932 | 101.73654244306418 | 7.0 | 283.7877166113501 | 3.0 | 39.0 | 1.0 | 300.9000000000001 | 1.0 | 3563.0 | 258 | 273 | 159 | 1439 | 0 | 1361 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PRESTACAO_CONTAS_REJEITADA | 11 | 680.4545454545455 | 274.0 | 940.1812977970114 | 51.5 | 837.5 | 25.0 | 1398.0 | 2.0 | 3172.0 | 60 | 0 | 47 | 29 | 0 | 90 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_APROVADA_AGUARDANDO_PLANO_TRABALHO | 0 |  |  |  |  |  |  |  |  |  | 0 | 0 | 1 | 0 | 0 | 0 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_CADASTRADA | 2314 | 41.80509939498704 | 3.0 | 236.70371561073713 | 1.0 | 9.0 | 1.0 | 28.0 | 1.0 | 3253.0 | 22 | 266 | 13 | 208 | 0 | 5642 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_COMPLEMENTADA_EM_ANALISE | 1139 | 24.68217734855136 | 5.0 | 93.27408704867015 | 2.0 | 16.0 | 1.0 | 46.0 | 1.0 | 2250.0 | 284 | 101 | 0 | 155 | 0 | 6091 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_COMPLEMENTADA_ENVIADA_ANALISE | 1061 | 28.61262959472196 | 4.0 | 165.8345668918031 | 1.0 | 10.0 | 1.0 | 35.0 | 1.0 | 3158.0 | 304 | 214 | 7 | 3324 | 0 | 3183 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_EM_ANALISE | 1203 | 43.295095594347465 | 8.0 | 131.8533201610443 | 2.5 | 26.5 | 1.0 | 79.0 | 1.0 | 2259.0 | 328 | 309 | 0 | 316 | 0 | 5887 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_EM_COMPLEMENTACAO | 1331 | 18.03305785123967 | 5.0 | 103.73371978601034 | 2.0 | 11.0 | 1.0 | 26.0 | 1.0 | 2973.0 | 126 | 400 | 4 | 329 | 0 | 6902 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_ENVIADA_ANALISE | 613 | 329.25448613376835 | 37.0 | 725.0778302827821 | 9.0 | 217.0 | 3.0 | 1019.0000000000003 | 1.0 | 3609.0 | 495 | 229 | 42 | 1653 | 0 | 5384 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_REJEITADA_IMPEDIMENTO_TECNICO | 11 | 613.0 | 405.0 | 690.6059658010493 | 137.5 | 863.5 | 27.0 | 1002.0 | 4.0 | 2390.0 | 0 | 0 | 2 | 20 | 0 | 66 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |
| PROPOSTA_REPROVADA | 51 | 402.15686274509807 | 235.0 | 499.72521939758127 | 47.5 | 549.0 | 21.0 | 1265.0 | 1.0 | 1923.0 | 1 | 3 | 15 | 23 | 0 | 283 | 0 | dias corridos entre registros observados | descritiva; não equivale automaticamente a espera ou inatividade |

## Municípios e modalidades

Os perfis municipais cobrem 223 municípios e mantêm todas as três modalidades. As faixas de densidade são descritivas e não definem representatividade ou seleção de estados. `TERMO DE COMPROMISSO` foi preservado independentemente da elegibilidade anterior da 5P.

## Validação Innovatis

A ficha contém 232 linhas, oito perguntas por estado, e todas as respostas permanecem `A validar com especialista`. A escolha de estados que representam espera ou impedimento fica deliberadamente adiada.

## Limitações

- O histórico é retrospectivo; a disponibilidade point-in-time não é demonstrada por este catálogo.
- A 5M documenta semântica administrativa, não a capacidade operacional da Innovatis.
- Empates temporais impedem a determinação da ordem interna.
- Municípios com baixa densidade têm suporte descritivo limitado.
- O mapa simplificado é apenas visualização com limiar de 1% das mudanças efetivas, não seleção substantiva.

## Restrições observadas

Treinamento: não executado. Novas coletas: não realizadas. Dependências: não instaladas. Operações Git: não executadas. Pacotes anteriores: preservados.
