# Limitações conhecidas

- O pacote não inclui SICONFI, Índice Fiscal, emendas, IBGE MUNIC, PNCP ou TSE na matriz preditiva principal.
- CAPAG está em subconjunto separado, com 720 observações e sem cobertura independente em validação/teste.
- `valor_repasse` e `valor_global` foram classificados como candidatos B e não entram na matriz principal.
- O contrato temporal dos históricos é auditado, mas a disponibilidade operacional completa ainda é parcial.
- O pacote é reproduzível a partir das matrizes 4C e dos hashes locais; a reconstrução integral desde todos os recursos brutos não é prometida neste artefato.
