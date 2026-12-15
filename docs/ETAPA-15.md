# Etapa 15 — Qualidade audiovisual

Ferramenta de inspeção de arquivos locais obtidos com autorização. Requer FFprobe instalado (FFmpeg).

Execute `python scripts/analisar_qualidade.py amostra.mp4 --saida qualidade.json`.

Relata resolução, classe por altura, codecs, FPS nominal, canais de áudio, frequência, duração e bitrate do contêiner quando disponíveis. Não consulta transmissões remotas, não mede congelamentos, quadros perdidos ou reprodução contínua. A classificação pela altura é aproximada e não indica qualidade perceptual. Nenhuma amostra foi fornecida ou medida nesta etapa.
