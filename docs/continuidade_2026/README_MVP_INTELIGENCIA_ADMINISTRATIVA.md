# README do MVP — Inteligência Administrativa

O MVP reúne o pacote 5Z, com dados e replay retrospectivo, e o pacote 5AA, com serviço experimental opcional. O navegador/frontend não deve carregar `.joblib`.

## Demo

Use `5z_20261204_r2.zip` e `5aa_mvp_preditivo_20261204_r7_demo.zip`. O modo demo permite consultas históricas, dossiês, cobertura, métricas, exemplos e replay. Não fabrica previsão para instrumento novo e informa `NAO_VALIDADO` quando a inferência online não está disponível.

## Experimental

Use o pacote restrito somente no ambiente autorizado. `M2_RandomForest_log1p_sem_ibge` é o candidato do MVP; M1 permanece para reprodução técnica das previsões 5X. Entradas inválidas retornam `INVALIDO`; resultados válidos retornam `EXPERIMENTAL`.

Leia `CONTRATO_INFERENCIA_MVP.json`, `GUIA_INTEGRACAO_BACKEND_FRONTEND.md`, `LIMITACOES_E_USO_RESPONSAVEL.md` e `MAPA_ARTEFATOS_PUBLICADOS.md`.
