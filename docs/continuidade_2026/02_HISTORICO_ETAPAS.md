# Histórico das etapas e inventário preliminar

O inventário abaixo foi conferido no worktree. A presença de um diretório não significa que todos os seus artefatos estejam prontos para publicação; cada pacote deve ser conferido por manifesto e checksum antes do staging.

| Grupo | Localização principal | Situação observada | Tratamento proposto |
|---|---|---|---|
| E06 | `dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/` | 21 arquivos rastreados no HEAD | Preservar integralmente |
| 4A–4G | relatórios/checkpoints na raiz e namespaces `dados/analitico/` | artefatos não rastreados presentes | Publicar documentação e metadados selecionados |
| 4J–4V | namespaces de recuperação, calibração, SICONFI e pacote fiscal | artefatos presentes, em grande parte não rastreados | Preservar scripts, contratos, relatórios e hashes; manter fontes grandes fora |
| 5E/5E.1 | `experimentos_multibase_5e/`, `sintese_resultados_5e1/` | artefatos e relatórios presentes | Publicar resultados documentais após revisão |
| 5F.1, 5H–5J | namespaces de atualização, fluxos e históricos administrativos | artefatos presentes | Publicar documentação e procedimentos; conferir caminhos absolutos |
| 5K | `dados/analitico/poc_historico_siconv_5k/` | ZIP nacional de aproximadamente 100 MiB | Não publicar diretamente; preservar hash e procedimento |
| 5L | `auditoria_populacional_transicoes_5l/` | 5.601 instrumentos e 154.567 eventos documentados | Publicar código, relatório e metadados; avaliar matrizes derivadas |
| 5M | `avaliacao_eventos_administrativos_5m/` | qualificação semântica presente | Publicar documentação, testes e contratos |
| 5N | `validacao_temporal_em_execucao_5n/` | auditoria temporal presente | Publicar resultados e limitações |
| 5O | `decisao_viabilidade_em_execucao_5o/` | decisão NO-GO documentada | Publicar decisão e gates |
| 5P | `experimento_velocidade_transicao_5p/` | experimento de duração presente | Candidato a publicação integral do namespace, sujeito a G4/G5 |
| 5Q | `diagnostico_estimadores_variaveis_5q/` | melhor experimento supervisionado conhecido | Publicar métricas, previsões e documentação; modelos binários requerem aprovação |
| 5R | `auditoria_tipologias_municipios_5r/` | 5.601/4.242 instrumentos; Caminho B | Candidato a publicação integral do namespace |
| 5S | `catalogo_estados_transicoes_5s/` | catálogo de 29 estados e transições | Candidato a publicação integral do namespace |
| 5T | `auditoria_viabilidade_teae_5t/` | D1/D2 e 12 testes aprovados | Candidato a publicação integral do namespace |

Scripts reexecutáveis estão em `scripts/`; módulos compartilháveis estão em `src/`; testes em `tests/`; documentação de etapas em `docs/` e checkpoints na raiz.
