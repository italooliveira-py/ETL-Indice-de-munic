# Plano de Validação 5G — condicionado

## Estado

A auditoria 5F encontrou 242 IDs posteriores a 2023, todos assinados em 2024. Não foram localizados instrumentos de 2025 ou 2026 nos snapshots locais. A coorte é independente dos 5.359 instrumentos maduros, mas somente um desfecho positivo/observável foi documentado no snapshot local de 2024-12-31.

## Pré-condições obrigatórias

1. Atualizar a fonte Transferegov e registrar data de extração, publicação e disponibilidade do evento.
2. Reconciliar os 242 instrumentos sem transformar maturidade lógica em rótulo.
3. Reconstruir os sete preditores E06 sem informação posterior à assinatura.
4. Resolver a categoria `TERMO DE COMPROMISSO` antes de aplicar qualquer transformação.
5. Obter evidência temporal admissível para TSE 2024, caso TSE permaneça no protocolo.
6. Manter CAPAG fora da afirmação PIT até prova de disponibilidade na data de assinatura.
7. Manter SICONFI apenas como sensibilidade não-PIT.

## Protocolo congelável

Aplicar os candidatos já executados na 5E — B0, B1, regressão logística e Random Forest — com as configurações e transformações registradas no inventário de modelos. Seeds, população, regras de elegibilidade e métricas devem ser congelados antes de ler os rótulos atualizados. A nova coorte não pode decidir algoritmo, variável, hiperparâmetro ou população.

O resultado deve ser reportado como validação temporal independente apenas se a observabilidade documental for comprovada. Caso contrário, permanecerá diagnóstico de disponibilidade.

## Proibições

Não treinar nesta etapa 5F, não calcular métricas agora, não usar a distribuição das classes para seleção, não alterar E06/5E/5E.1 e não realizar coleta externa sem autorização específica.
