# Relatório de auditoria 4D

O pacote foi criado na branch `feature/transferegov-historico-execucao`, sobre o commit `20eae2264dccbfc42eb98ab2610839276f53a37a`, sem operação Git. A entrada é a versão 4C `4c5e7a1b3d9f0c2e6a8b`.

Gates aprovados: partições sem sobreposição de `nr_convenio`, alvo não nulo, 242 censurados fora das partições, hashes locais gerados, ausência de segredos nos artefatos e escopo de preditores principais limitado aos campos A. Gate parcial: disponibilidade point-in-time independente dos preditores. CAPAG foi preservada como classificação textual em recorte separado.

Resultados: treino 3.711 (2008–2019), validação 1.023 (2020–2021), teste 625 (2022–2023), CAPAG 720 e censurados 242. Nenhum treinamento foi executado e nenhum aplicativo foi alterado. O pacote está apto para revisão da equipe de modelagem com as limitações documentadas; publicação definitiva e commit permanecem não autorizados nesta execução.
