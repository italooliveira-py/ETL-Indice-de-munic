# Reconciliação financeira 2024

O E06 define Y=0 quando há primeiro desembolso positivo dentro da janela inclusiva de 365 dias e Y=1 quando não há esse evento observado. Foram utilizados apenas eventos associados aos 242 IDs e `valor > 0`.

Eventos associados: 202; eventos positivos: 202; positivos até 365 dias: 40; positivos após 365 dias: 162; duplicidades por `id_desembolso`: 0.

L0=30, L1=124, L2=88, L3=0, L4=0. Eventos após 365 dias foram mantidos separadamente e não transformaram o rótulo em Y=0. Instrumentos sem evento permaneceram L2 por cautela documental.

O schema não fornece tipo de movimentação, cancelamento ou estorno; por isso a equivalência semântica foi condicionada e nenhum cancelamento foi inferido.
