# Relatório Etapa 4E — qualificação da base de modelagem

## Resumo executivo

A auditoria preservou a população madura do pacote 4D: 5.359 instrumentos, 223 municípios e seis preditores históricos A. A matriz estrita foi produzida sem variáveis futuras, fiscais não comprovadas, emendas, PNCP ou TSE. A matriz exploratória mantém CAPAG textual como bloco B restrito, com 720 instrumentos, sem conversão para escore.

## Diagnóstico e recuperação

O SICONFI armazenado contém 5.196 registros de extrato e evidência de entrega/homologação, mas não um snapshot histórico reproduzível dos valores DCA/RGF no instante da previsão. Cobertura SICONFI point-in-time promovida: 0; os valores permanecem descritivos/futuros.

Os 16 recursos CAPAG já coletados foram preservados com hashes e metadados. A cobertura elegível segue em 720 instrumentos; não foi encontrada evidência suficiente para promover as demais classificações sem risco de usar publicação posterior ou correspondência incompleta.

O histórico Transferegov M1 foi validado como conjunto de seis variáveis A, com eventos anteriores à previsão conforme a reconciliação 3B. Não foram adicionadas taxas ou medianas novas sem uma fonte independente de disponibilidade.

PNCP, TSE e emendas não foram incorporados. A auditoria existente não fornece evidência point-in-time suficiente para PNCP/emendas nesta execução; TSE permanece contexto potencial e não foi usado como proxy de gestão.

## Desfecho e partições

O hand-off mantém 3.711 treino (2008–2019), 1.023 validação (2020–2021) e 625 teste (2022–2023), sem sobreposição de instrumentos. O alvo não é preditor; os 242 censurados permanecem em `instrumentos_excluidos.csv`. As datas de observação e censura são mantidas nos artefatos 4C de auditoria, pois o pacote 4D deliberadamente entrega apenas a população madura.

## Ganhos e limites

Não houve aumento artificial de cobertura: a população e os seis preditores A permanecem iguais ao 4D. O ganho é de qualificação, separação explícita entre matriz estrita/exploratória, inventário completo, lista real de censurados e hashes reproduzíveis. O ponto-in-time conjunto fiscal continua parcial, com SICONFI em zero e CAPAG restrita.

## Testes e continuidade

Os cinco testes do módulo 4E passaram. Foram registrados dois ajustes de compatibilidade: colunas de censura e data de observação não estão no hand-off maduro 4D e são opcionais no validador. Nenhum treinamento ou operação Git foi executado. A base está disponível para a equipe de modelagem sob as limitações descritas; publicação definitiva requer revisão.
