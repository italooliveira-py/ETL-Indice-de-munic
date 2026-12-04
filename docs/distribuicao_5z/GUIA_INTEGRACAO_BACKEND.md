# Guia de integração backend

1. Extraia o ZIP em diretório imutável.
2. Leia `manifestos/manifesto_5z.json` e valide `manifestos/checksums.sha256`.
3. Instale somente as dependências já usadas pelo projeto: Python, pandas e pyarrow.
4. Carregue o bundle com `load_bundle(caminho_do_bundle)`.
5. Use os identificadores `codigo_ibge` e `instrument_id`; não faça relacionamento por nome de município.
6. Propague o estado da resposta para a API e para a interface.
7. Trate `INDISPONIVEL` como ausência de linha, não como zero.
8. Mantenha `RETROSPECTIVO` separado de `EXPERIMENTAL` e `BLOQUEADO`.

O script de consumidor incluído é offline e não acessa rede, modelos serializados ou fontes externas.
