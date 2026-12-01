# Pacote de delegacao da equipe - Etapa 5J

Nenhuma tarefa delegada e considerada concluida automaticamente.

## F1 - Fontes oficiais
- Objetivo: localizar recursos historicos oficiais e suas versoes.
- Perguntas: quais arquivos/API preservam historico e data de disponibilidade?
- Fontes prioritarias: Transferegov APIs, catalogo de dados abertos, Portal da Transparencia.
- Evidencias necessarias: URL, versao, layout, timestamps e hashes.
- Formato: tabela de recursos + arquivos originais.
- Aceite: recurso oficial acessivel e sem ambiguidade de escopo.
- Dependencias: acesso publico e documentacao.
- Riscos: snapshots sem PIT.

## F2 - Identificadores e interoperabilidade
- Objetivo: comprovar equivalencia entre IDs de propostas, parcerias e instrumentos.
- Perguntas: existe chave oficial entre Discricionarias e Gestao de Parcerias?
- Fontes prioritarias: OpenAPI, manuais e layouts oficiais.
- Evidencias necessarias: campo, semantica e exemplo vinculavel.
- Formato: grafo de chaves e casos positivos/negativos.
- Aceite: correspondencia documental ou deterministica com multiplos atributos.
- Dependencias: identificadores de origem.
- Riscos: IDs numericamente semelhantes em modulos distintos.

## F3 - Execucao financeira
- Objetivo: demonstrar cobertura de desembolsos e ausencia de eventos.
- Perguntas: qual fonte cobre a janela integral e a modalidade?
- Fontes prioritarias: desembolsos, ordens bancarias, pagamentos e Portal da Transparencia.
- Evidencias necessarias: identidade do instrumento, janela, atualizacao e regras de cobertura.
- Formato: log de eventos e matriz de cobertura.
- Aceite: acompanhamento documentado, nao apenas eventos positivos.
- Dependencias: chave do instrumento.
- Riscos: confundir pagamento ao favorecido com primeiro desembolso do instrumento.

## F4 - Regras administrativas e modalidades
- Objetivo: interpretar estados e transicoes por modalidade.
- Perguntas: quais mudancas sao progresso formal e quais sao apenas snapshots?
- Fontes prioritarias: manuais e dicionarios oficiais.
- Evidencias necessarias: codigos, definicoes, ordem admissivel e excecoes.
- Formato: catalogo de estados/transicoes.
- Aceite: regra aplicavel e documentada.
- Dependencias: historico datado.
- Riscos: converter qualquer mudanca ou desembolso em progresso.

## F5 - Metodologia cientifica e aplicacao empresarial
- Objetivo: definir usos descritivos e requisitos para futura validacao.
- Perguntas: qual unidade, horizonte e contrato sao sustentaveis?
- Fontes prioritarias: protocolo academico e requisitos da equipe.
- Evidencias necessarias: PIT, suporte de classes, cobertura e independencia temporal.
- Formato: parecer metodologico.
- Aceite: nenhuma modelagem liberada sem os gates J1-J4.
- Dependencias: resultados F1-F4.
- Riscos: vazamento e generalizacao de amostras selecionadas.
