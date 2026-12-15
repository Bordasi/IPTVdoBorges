# Etapa 14 — Auditoria operacional

Execute `python scripts/auditar_fontes.py` em ambiente confiável, apenas com fontes oficiais aprovadas manualmente.

- Consulta HTTP com leitura inicial de até 4096 bytes, sem redirecionamentos.
- Histórico em `relatorios/historico.json` e resumo em `relatorios/auditoria.json`.
- Estabilidade calculada sobre até 30 observações, com mínimo de cinco: regular >=90%, intermitente >=50%, baixa abaixo de 50%.
- Latência inclui conexão e leitura inicial.
- Disponibilidade HTTP não comprova reprodução, qualidade ou autorização.
- Não remove canais automaticamente nem contorna bloqueios.

O catálogo vazio não permite medições reais. Não há agendamento nesta etapa.
