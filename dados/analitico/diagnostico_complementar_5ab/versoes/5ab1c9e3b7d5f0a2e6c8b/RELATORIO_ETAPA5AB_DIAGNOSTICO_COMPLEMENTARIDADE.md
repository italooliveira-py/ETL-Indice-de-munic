# Relatório Etapas 5A e 5B — diagnóstico de complementaridade

## Escopo

O diagnóstico compara E06, TSE 5A, emendas 5B e referências fiscais 4V/4L. Não modifica as matrizes fiscais, não integra uma base multibase definitiva e não executa treinamento.

## Instrumentos com nova informação

- TSE: 5359 instrumentos, por calendário e resultados ordinários recuperados.
- Emendas E3: 1648 instrumentos com alguma contagem retrospectiva não-PIT.
- TSE e emendas: 1648 instrumentos.
- Fiscal S1 e TSE: 3222; fiscal S1 e emendas: 1648.

Detalhamento por partição: `cobertura_incremental.csv`; populações comuns: `populacoes_comuns.csv`.

## Cobertura e temporalidade

O TSE possui calendário estrutural para a população E06 e resultados de prefeito para os municípios PB; a validade de divulgação point-in-time não foi promovida a A. A 5B tem relações territoriais R1, mas nenhuma data de disponibilidade de emenda comprovada; por isso E0 foi bloqueado, E1/E2 não foram criados e E3 ficou segregado como retrospectivo D.

As referências CAPAG/SICONFI continuam condicionadas conforme 4V; as contagens publicadas e as matrizes S1/S2/S3 não foram alteradas. Na 5B, o manifesto legado declara 2020–2024, mas as relações normalizadas contêm 2025–2026; essa divergência foi preservada como pendência e os anos posteriores não foram usados nas janelas E3.

## Contratos G0–G3

G0 está preparado como referência E06. G1 está condicionado à validação temporal do TSE. G2 e G3 estão condicionados e bloqueados para interpretação PIT enquanto E3 não tiver disponibilidade histórica comprovada. Nenhum contrato foi treinado.

## Testes e limitações

- Verificações alternativas reproduzíveis executadas: AST, funções temporais, integridade ZIP TSE, cardinalidade, IDs, municípios, splits, alvo, relações 1.684/1.115/446, hashes e preservação das referências.
- `pytest` não foi executado porque não está instalado no ambiente; os testes formais foram substituídos por verificações diretas, sem declarar suíte pytest aprovada.
- Não houve nova coleta na 5B. Os arquivos TSE oficiais recuperados na 5A estão preservados com hashes.

## Desfecho

**TREINAMENTO REALIZADO:** não.

**EXPANSÃO TERRITORIAL:** não; somente Paraíba.

**OPERAÇÕES GIT:** não.

**E06 PRESERVADO:** sim.

**PACOTE 4V PRESERVADO:** sim.

**PRONTO PARA ETAPA 5C:** condicionado à decisão sobre disponibilidade temporal das emendas e eventual instalação autorizada de pytest para suíte formal.
