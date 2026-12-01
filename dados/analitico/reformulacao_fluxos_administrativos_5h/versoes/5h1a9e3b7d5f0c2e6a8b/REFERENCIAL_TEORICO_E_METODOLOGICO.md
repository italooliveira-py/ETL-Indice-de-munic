# Referencial teorico e metodologico

## Referencias verificadas

- L1: Gori, Giuseppe F.; Lattarulo, Patrizia; Mariani, Marco (2017). Understanding the procurement performance of local governments: A duration analysis of public works. Environment and Planning C: Politics and Space, 35(5). DOI/fonte: 10.1177/0263774X16680109
- L2: Verenich, Ilya; Dumas, Marlon; La Rosa, Marcello; Maggi, Fabrizio Maria; Teinemaa, Irene (2019). Survey and cross-benchmark comparison of remaining time prediction methods in business process monitoring. ACM Transactions on Intelligent Systems and Technology, 10(4). DOI/fonte: 10.1145/3331449
- L3: van Houwelingen, Hans C. (2007). Dynamic Prediction by Landmarking in Event History Analysis. Scandinavian Journal of Statistics, 34(1), 70-85. DOI/fonte: 10.1111/j.1467-9469.2006.00529.x
- L4: van der Aalst, Wil M. P. (2016). Process Mining: Data Science in Action. 2nd ed. Springer. DOI/fonte: 10.1007/978-3-662-49851-4
- L5: TCU, Acordao 539/2016-Plenario, TC 010.247/2015-7; experience with predictive risk of failure in voluntary transfers. DOI/fonte: https://portal.tcu.gov.br/imprensa/noticias/tcu-elabora-modelo-preditivo-de-analise-de-riscos-relacionados-a-transferencias-voluntarias
- L6: Portaria Conjunta MGI/CGU no 41, de 31 de outubro de 2023. DOI/fonte: https://www.gov.br/transferegov/pt-br/sobre/analise-informatizada-dos-instrumentos-do-transferegov.br/portaria-conjunta-mgi-cgu-no-41-de-31-de-outubro-de-2023

## Leitura metodologica

A literatura sustenta a utilidade conceitual de analise de duracao, landmarking e logs de eventos quando ha casos, eventos e timestamps observaveis. Ela nao demonstra que esses metodos sejam validos no conjunto do projeto. A experiencia do TCU mostra que risco de fracasso, irregularidade e prestacao de contas sao desfechos administrativos distintos de nao desembolso.

## Distincoes mantidas

- Conclusao da literatura: duracao e monitoramento de processos exigem observabilidade temporal e definicao clara do evento.
- Hipotese do projeto: o tempo ate o primeiro desembolso pode ser mais aderente ao processo financeiro do que um rótulo binario de 365 dias.
- Resultado dos dados: apenas 154 dos 242 instrumentos tem primeira data positiva no artefato local; situacoes administrativas historicas nao foram reconstruidas.

## Risco de inferencia

Nenhum indicador municipal foi tratado como causa de atraso. Nenhuma situacao atual foi retroprojetada como transicao passada.
