# Etapa 16 — Metadados e EPG

O gerador M3U inclui tvg-id, tvg-name, group-title, logo opcional aprovada e referência ao EPG da branch main.
Para logos, preencher logo_url, logo_autorizada=true e logo_evidencia_autorizacao no catálogo de fontes. Usar apenas imagens autorizadas.
Em catalogo/programacao.json, cada programa possui canal_id, titulo, descricao opcional, inicio e fim ISO 8601 com fuso, status e evidencia_autorizacao.
Executar com Python 3.9 ou superior:
- python scripts/gerar_epg.py
- python scripts/gerar_playlist.py

O XMLTV usa o mesmo identificador do canal na M3U, valida horários e rejeita sobreposições. Aprovação é manual; o código não verifica direitos de uso. Não há coleta automática de programação ou logos. O catálogo permanece vazio e o endereço público do EPG só funcionará após publicação na main.
