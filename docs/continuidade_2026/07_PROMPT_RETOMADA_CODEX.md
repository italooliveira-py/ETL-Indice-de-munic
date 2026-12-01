# Prompt de retomada

Você está retomando o projeto `ETL-Indice-de-munic` após a auditoria de preservação de dezembro de 2026.

1. Confirme o remoto oficial e a branch de continuidade antes de qualquer escrita Git.
2. Leia `docs/continuidade_2026/00_LEIA_PRIMEIRO.md` até `10_RECUPERACAO_EM_OUTRA_MAQUINA.md`.
3. Preserve o pacote E06 rastreado em `dados/analitico/pacote_final_modelagem_e06/`.
4. Não trate os números da 5Q como previsão operacional geral.
5. Não confunda as populações de 5.601, 4.242 e 5.359 instrumentos.
6. Consulte os manifestos e `checksums.sha256` de cada pacote antes de usar seus dados.
7. Não inclua ZIPs nacionais, bases brutas, caches, credenciais, modelos ou Parquets volumosos sem aprovação explícita.
8. Use caminhos relativos a `<repo-root>`; não dependa de caminhos absolutos da máquina anterior.
9. Não treine modelos nem faça novas coletas durante a recuperação documental.
10. Antes de commit ou push, apresente novamente G1–G8, a lista exata de staging e o diff.
