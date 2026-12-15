# Catálogo de fontes
Cada registro em fontes.json possui os campos id, nome, grupo, titular, url, evidencia_autorizacao, revisor, data_revisao (AAAA-MM-DD) e status (pendente, aprovada ou rejeitada).
A aprovação é manual e exige evidência de autorização para inclusão em playlist pública. A existência de uma URL acessível não comprova autorização.
Não inclua credenciais ou URLs privadas, nem mesmo em registros pendentes, pois este repositório é público.
Execute na raiz: python scripts/gerar_playlist.py
O gerador valida estrutura e duplicidades; não comprova direitos nem disponibilidade de rede. URLs com parâmetros são excluídas por precaução.
