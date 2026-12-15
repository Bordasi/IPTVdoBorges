# Etapa 17 — Automação GitHub

O workflow gera M3U e XMLTV em alterações no catálogo ou scripts, permite execução manual e prevê auditoria diária às 09:30 UTC (06:30 em Brasília).
Execuções agendadas e a interface manual dependem da presença do workflow na branch padrão e das configurações do GitHub Actions.
O job tem permissão de leitura e armazena resultados como artefatos por 30 dias. Não altera a main nem publica automaticamente a lista RAW.
O histórico de auditoria é restaurado por cache quando disponível; o cache pode expirar e não é armazenamento permanente.
A auditoria consulta apenas fontes aprovadas manualmente; não constitui prova de reprodução ou direitos.
A geração com catálogo vazio produz apenas a estrutura, sem canais ou programas. Não foram realizados testes reais de transmissão.
