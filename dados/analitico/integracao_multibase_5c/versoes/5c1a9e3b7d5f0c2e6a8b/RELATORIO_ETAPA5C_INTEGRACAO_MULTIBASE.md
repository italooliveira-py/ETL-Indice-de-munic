# Relatório Etapa 5C — Integração Multibase

## Decisão

Foi produzida uma arquitetura multibase experimental M0–M7 com população integral E06. M0 é o benchmark; M1–M7 são contratos condicionados. Emendas 5B.1 permanecem fora da matriz preditiva principal.

## Cinco dimensões originais

- Índice Fiscal: parcialmente representado por CAPAG/SICONFI; nenhum índice próprio foi criado.
- Endividamento Bruto: DCB/RCL recuperados fora das matrizes, anos-base 2022–2025; não elegíveis para antecedentes do treino.
- Emendas nos últimos quatro anos: bloqueadas; E3 retrospectivo preservado apenas na origem.
- Histórico de pagamento: disponível no E06, referente a instrumentos Transferegov, não a todos os pagamentos municipais.
- Solvência Fiscal: parcialmente representada por componentes CAPAG/SICONFI; sem escore composto.

## Contratos e cobertura

Todos os contratos preservam 5.359 linhas, 223 municípios, alvo e partições. M3/M4/M6/M7 preservam S1/S2/S3. A cobertura detalhada está em `auditoria/` e as populações comuns em `contratos/populacoes_comuns.csv`.

## Temporalidade

TSE T0 é C e T1 é B; CAPAG é B; SICONFI é B/D. Metadados de disponibilidade, idade e nível de evidência não foram incluídos como preditores. Não foram identificadas informações futuras nas seleções TSE; emendas foram excluídas.

## Qualidade e redundância

Foram produzidos perfis por variável, partição, ano, município e modalidade, além de associações descritivas. Correlação não foi usada para eliminar campos nem houve seleção supervisionada. CAPAG e SICONFI têm relação hierárquica/conceitual, mas não são equivalentes; ano de assinatura e calendário eleitoral podem ser temporalmente redundantes.

## Integridade

Hashes anteriores coincidem, cardinalidade e IDs são preservados, `n_all <= n_any` foi verificado, e o alvo não tem nulos. `pytest` não foi executado por ausência no ambiente; verificações alternativas foram executadas. Não houve treinamento, expansão territorial ou Git.

**PACOTE MULTIBASE EXPERIMENTAL:** homologável condicionalmente para uso estrutural, não para validade PIT integral.

**PRONTO PARA PLANEJAMENTO ESTATÍSTICO:** condicionado à revisão temporal e à autorização explícita de modelagem.
