# Matriz de prontidão MVP 5AA

| Componente | Estado | Evidência/limite |
|---|---|---|
| Carregamento autenticado | APROVADO | Hash, origem e ambiente verificados antes do load. |
| Inferência individual | APROVADO_COM_RESTRICOES | Experimental; somente modalidades modeladas. |
| Inferência em lote | APROVADO_COM_RESTRICOES | Falha individual não interrompe o lote. |
| Reprodução 5X | APROVADO_COM_RESTRICOES | M1 separado do candidato M2; tolerância registrada. |
| Replay temporal | APROVADO_COM_RESTRICOES | Validação/teste históricos; não prospectivo. |
| Auditoria PIT | APROVADO | Três features classificadas na assinatura. |
| Cenários/intervalos | BLOQUEADO | Sem calibração independente. |
| Validação prospectiva | NAO_VALIDADO | Amostra independente madura indisponível. |
| Dossiê integrado | APROVADO_COM_RESTRICOES | Blocos retrospectivo, replay e experimental separados. |
| Pacote público | APROVADO_COM_RESTRICOES | Replay/documentação; sem modelos. |
| Pacote backend restrito | MVP_EXPERIMENTAL_FUNCIONAL | Modelos autenticados e serviço executável. |
