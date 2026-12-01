# Checkpoint de Continuidade — Etapa 4R

- Namespace: `dados/analitico/homologacao_contabil_siconfi/versoes/4r1a7c9e3b5d0f2e6a8c/`.
- Homologação: parcial; cinco indicadores disponíveis para uso experimental condicionado.
- Expansão: 203 municípios novos × 2015–2016; 406 respostas HTTP 200.
- Itens brutos novos: 213.096; observações combinadas: 843.
- Matrizes S1/S2/S3: 5.359 instrumentos, IDs únicos, alvo e partições preservados.
- Treinamento: não executado.
- E06, 4P e 4Q: preservados; nenhuma versão anterior sobrescrita.
- Git: nenhuma operação executada.

## Gates

- Rubricas e contas: conferidas; sem dupla contagem.
- Fluxos e estoques: separados.
- Nulos: preservados.
- Seleção as-of: aplicada com S1=120, S2=123 e S3=150 dias.
- Hashes: verificados pelo `checksums.sha256`.
- Pytest: não executado; testes independentes executados.

## Limitação decisiva

A cobertura de qualquer indicador aumentou, mas a cobertura conjunta dos cinco permaneceu em 273 instrumentos de treino. F2 e F3 continuam condicionados e não devem ser tratados como contratos treináveis ou como PIT certificado.

Não iniciar coleta 2008–2014 automaticamente. Uma próxima etapa deve investigar formalmente disponibilidade, leiautes e comparabilidade anteriores a 2015.
