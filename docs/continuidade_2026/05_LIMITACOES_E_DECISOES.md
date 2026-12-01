# Limitações e decisões preservadas

## Limitações científicas

- Disponibilidade histórica point-in-time de CAPAG e SICONFI não foi demonstrada para todos os preditores.
- A presença de um estado administrativo não prova duração operacional nem espera causal.
- O teste da 5Q é reutilizado; não é validação temporal independente.
- A população de 4.242 instrumentos da 5Q não deve ser confundida com os 5.601 instrumentos originais.
- Há seleção para instrumentos com evento observado e possíveis efeitos de truncamento em coortes recentes.
- Dependência municipal, modalidade, concentração temporal e suporte amostral limitam extrapolações.
- TEAE-P, TEAE-PT e TEAE-PC são descrições históricas condicionadas, não alvos supervisionados aprovados.

## Decisões metodológicas

- IBGE MUNIC permanece fora do modelo principal, sem exclusão dos dados existentes.
- PNCP e TSE permanecem reservados para experimentos posteriores.
- Componentes fiscais não são convertidos automaticamente em um escore arbitrário.
- Categorias CAPAG não são transformadas em pontuações numéricas sem regra autorizada.
- Ausências não são convertidas em zeros.
- O E06 e suas versões publicadas não devem ser sobrescritos.
- Nenhuma alteração desta preparação autoriza treinamento, coleta nova ou inferência de risco.

## Limitação de portabilidade detectada

Foram encontrados manifestos históricos contendo caminhos absolutos do computador original. As três especificações `docs/etl/` foram normalizadas para `<repo-root>`/`python`. O manifesto científico 5F foi preservado com seu checksum original e recebeu uma cópia de continuidade com chaves relativas em `sanitizados/manifesto_5f_relativo.json`; a cópia não substitui o pacote congelado.

Os 20 modelos `.joblib` foram auditados somente por leitura estrutural e hash. Permanecem no disco, mas foram retirados do staging e não entram neste commit. Qualquer desserialização futura exige verificação do hash e ambiente compatível; nenhuma inferência foi validada nesta preparação. O manifesto 5F original e seu encadeamento não foram alterados nem incluídos no staging.

Os manifestos e checksums científicos de 5P e 5Q permanecem imutáveis e, por isso, continuam referenciando os modelos excluídos. A reprodução integral desses dois pacotes exigirá recuperar os 20 `.joblib` a partir do armazenamento local preservado e conferir seus hashes antes do uso.
