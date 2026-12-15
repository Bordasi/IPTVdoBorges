"""Inspeção local de amostras audiovisuais obtidas com autorização."""
import argparse
import json
import subprocess
from pathlib import Path

def analisar(arquivo):
    arquivo = Path(arquivo).resolve(strict=True)
    if not arquivo.is_file() or arquivo.suffix.lower() not in {".mp4", ".mkv", ".ts", ".mov", ".webm"}:
        raise ValueError("Informe um arquivo audiovisual local compatível")
    comando = ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
               "-show_streams", "-show_format", "-of", "json", str(arquivo)]
    processo = subprocess.run(comando, capture_output=True, text=True, timeout=30, check=True)
    dados = json.loads(processo.stdout)
    faixas = dados.get("streams", [])
    videos = []
    audios = []
    for faixa in faixas:
        if faixa.get("codec_type") == "video":
            altura = faixa.get("height", 0)
            videos.append({"codec": faixa.get("codec_name"), "largura": faixa.get("width"),
                           "altura": altura, "fps_nominal": faixa.get("r_frame_rate"),
                           "classe": "4K ou superior" if altura >= 2160 else "Full HD" if altura >= 1080 else "HD" if altura >= 720 else "SD" if altura else "indefinida"})
        elif faixa.get("codec_type") == "audio":
            audios.append({"codec": faixa.get("codec_name"), "canais": faixa.get("channels"),
                           "frequencia_hz": faixa.get("sample_rate")})
    formato = dados.get("format", {})
    return {"arquivo": arquivo.name, "video": videos, "audio": audios,
            "duracao_s": formato.get("duration"), "bitrate_bps": formato.get("bit_rate"),
            "container": formato.get("format_name"),
            "escopo": "Metadados de amostra local; não comprova reprodução contínua"}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    try:
        resultado = json.dumps(analisar(args.arquivo), ensure_ascii=False, indent=2)
        if args.saida:
            args.saida.write_text(resultado + "\n", encoding="utf-8")
        print(resultado)
    except (OSError, ValueError, subprocess.SubprocessError) as erro:
        parser.exit(1, f"Falha na análise: {erro}\n")
