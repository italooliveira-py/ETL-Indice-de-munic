# Recuperação em outra máquina

## Clone e identificação

Após a publicação aprovada:

```powershell
git clone https://github.com/italooliveira-py/ETL-Indice-de-munic.git
cd ETL-Indice-de-munic
git branch -a
git switch --track origin/docs/preservacao-etapas-e06-5t
```

Confirme o hash do commit informado no PR. Não use `main` como substituto da branch de continuidade sem verificar o conteúdo.

## Ordem de recuperação

1. Leia `docs/continuidade_2026/00_LEIA_PRIMEIRO.md`.
2. Instale o ambiente isolado segundo `09_REPRODUCAO_AMBIENTE.md`.
3. Verifique E06 com `verify_package.py`.
4. Confira manifestos e checksums dos namespaces 5P–5T.
5. Recupere dados do Grupo C a partir do armazenamento externo ou das fontes oficiais indicadas nos manifestos.
6. Compare os hashes recuperados antes de executar scripts.
7. Execute primeiro testes unitários e verificações de integridade; não treine modelos automaticamente.

## O que não está garantido pelo clone

Os dados brutos nacionais, ZIPs, Parquets volumosos e alguns snapshots locais não estarão disponíveis apenas pelo clone. A recuperação integral exige o armazenamento externo correspondente ou reconstrução oficial. Enquanto essa estratégia não for validada, o projeto não deve ser declarado integralmente recuperável.

## Regra de portabilidade

Use caminhos relativos a `<repo-root>`. Caminhos absolutos presentes em manifestos históricos são evidência de proveniência e não instruções de execução.
