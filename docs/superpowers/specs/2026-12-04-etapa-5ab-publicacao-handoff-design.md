# Etapa 5AB — publicação, portabilidade e handoff

## Intenção

Publicar a continuidade da Inteligência Administrativa em um commit seguro e
rastreável, preservar os artefatos 5V/5X/5Z/5AA sem duplicar grandes Parquets
no histórico Git, e entregar documentação suficiente para outra máquina e para
as equipes frontend/backend retomarem o trabalho.

## Objetivos

- Auditar o estado local e remoto antes da publicação.
- Publicar código, testes, contratos, documentação e manifestos não sensíveis.
- Validar novamente os ZIPs 5Z r2, 5AA r7 restrito e 5AA r7 demonstrativo sem
  reconstruí-los ou sobrescrevê-los.
- Criar continuidade, handoff, restauração, mapa de artefatos, matriz de
  funcionalidades, limitações e relatório de publicação.
- Fazer stage por lista explícita, criar commit específico e executar push normal.
- Verificar o HEAD remoto e manter os modelos fora de qualquer destino público.

## Não objetivos

- Não modificar Data Marts, modelos `.joblib` ou ZIPs existentes.
- Não publicar o pacote restrito no repositório público ou em Release pública.
- Não incluir dados fiscais, SICONFI, CAPAG, TSE, emendas ou TED/MPA.
- Não inventar endpoints HTTP nem declarar validação prospectiva.

## Abordagens consideradas

1. **Commit amplo com todos os dados locais:** rejeitado por misturar demandas,
   duplicar dados grandes e expor artefatos que não pertencem à Inteligência
   Administrativa.
2. **Commit mínimo somente com documentação:** insuficiente para continuidade,
   pois não publica o motor, testes e contratos necessários.
3. **Commit seletivo de código/documentação + artefatos imutáveis externos:**
   escolhido. Mantém o GitHub público seguro, permite recuperação por hash e
   preserva o pacote restrito localmente até existir destino privado verificável.

## Desenho aprovado

O commit incluirá somente arquivos relacionados à Inteligência Administrativa:
scripts 5V–5AA, testes correspondentes, contratos, documentação 5Z/5AA,
documentos novos de continuidade e manifestos públicos de artefatos. Os ZIPs
5Z e 5AA serão validados localmente e referenciados por nome, tamanho e SHA-256;
não serão adicionados ao histórico regular do Git. O pacote demonstrativo poderá
ser anexado a uma Release pública somente após confirmação de que contém zero
modelos e zero segredos. O pacote restrito será classificado como publicação
pendente/controlada, pois o repositório é público.

## Verificação

Antes do commit: auditoria de segredos, estrutura e checksums dos três ZIPs,
testes 5Z/5AA e teste de restauração em diretório temporário. Depois do commit:
push normal, comparação do HEAD local com `origin/feature/transferegov-historico-execucao`
e relatório final sem inventar URL de artefato que não tenha sido obtida.
