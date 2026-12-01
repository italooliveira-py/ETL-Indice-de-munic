# Diagnóstico da divergência temporal

O manifesto da versão 5B declarava 2020–2024, mas `emendas_eventos_normalizados.parquet` contém os anos 2020–2026. A divergência está nos valores do campo `ano_emenda` do próprio arquivo normalizado, não em uma agregação da matriz E3. A causa comprovada é manifesto desatualizado ou incompleto em relação ao artefato que foi efetivamente preservado. Não há campos de data de extração ou primeira divulgação que permitam distinguir incorporação posterior de arquivo ou atualização de snapshot.

Os anos 2025–2026 foram separados em `relacoes_2025_2026.parquet` e não entram em preditores para instrumentos 2008–2023.
