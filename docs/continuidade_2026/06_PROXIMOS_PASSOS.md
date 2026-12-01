# Próximos passos recomendados

1. Revisar o inventário e o manifesto de staging explícito.
2. Manter os 20 `.joblib` fora deste commit; eles permanecem no disco para avaliação posterior, sem desserialização.
3. Manter fora do staging o manifesto 5F com caminhos absolutos e usar somente a cópia relativa.
4. Confirmar estratégia para ZIPs nacionais, fontes brutas e matrizes volumosas.
5. Reexecutar apenas testes que não treinem modelos; 5P/5Q permanecem não executados por essa restrição.
6. Submeter os gates G1–G8 à revisão humana.
7. Não criar branch, commit, push ou PR nesta fase; a publicação depende de autorização posterior.

Não recomendar merge automático nem treinamento automático como próximo passo.

## Gates na auditoria atual

| Gate | Situação | Evidência ou pendência |
|---|---|---|
| G1 — identidade | APROVADO | remoto correto; branch e upstream confirmados; divergência `0/0` |
| G2 — integridade | CONDICIONADO | checksums E06 e 5P–5T sem falhas; `verify_package.py` não executou nesta máquina por ausência de `pyarrow` |
| G3 — completude | CONDICIONADO | código, testes, relatórios e checkpoints localizados; fontes grandes ainda separadas |
| G4 — segurança | CONDICIONADO | nenhum segredo detectado; revisão de licenças/conteúdo dos derivados ainda necessária |
| G5 — tamanho | APROVADO para a seleção candidata | candidato com 32,91 MiB e nenhum arquivo acima de 50 MiB; Grupo C excluído |
| G6 — reprodutibilidade | CONDICIONADO | documentação criada e referências locais normalizadas; fontes grandes ainda dependem de backup externo |
| G7 — compatibilidade Git | APROVADO CONDICIONAL | branch/upstream sem divergência; índice contém somente os 633 caminhos do manifesto explícito |
| G8 — revisão humana | PENDENTE | exige aprovação expressa antes de commit, push e PR; o staging está preparado, sem publicação |

## Verificação nesta máquina

O Python disponível é 3.12.10 ARM64 e não possui `pyarrow`. A verificação estrutural do E06 e os testes 5R/5S/5T que leem Parquet ficaram condicionados ao ambiente; não houve instalação nem treinamento. Os checksums do E06 (19 entradas) e dos pacotes 5P–5T (32, 38, 22, 14 e 16 entradas) foram conferidos sem falhas.
