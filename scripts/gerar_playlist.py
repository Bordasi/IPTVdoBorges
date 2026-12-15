"""Gera a playlist exclusivamente a partir de fontes aprovadas manualmente."""
import json
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parents[1]

def texto(valor):
    if not isinstance(valor, str) or not valor.strip() or any(c in valor for c in '\r\n"'):
        raise ValueError("Campo textual inválido")
    return valor.strip()

def url_publica(valor):
    valor = texto(valor)
    partes = urlsplit(valor)
    if partes.scheme != "https" or not partes.hostname or partes.username or partes.password or partes.query or partes.fragment or any(c.isspace() for c in valor):
        raise ValueError("URL deve ser HTTPS pública, sem credenciais, parâmetros ou fragmentos")
    return valor

def gerar(catalogo):
    linhas = ['#EXTM3U x-tvg-url="https://raw.githubusercontent.com/Bordasi/IPTVdoBorges/main/epg.xml"']
    ids, urls = set(), set()
    for fonte in catalogo["fontes"]:
        if fonte.get("status") != "aprovada":
            continue
        identificador = texto(fonte["id"])
        nome = texto(fonte["nome"])
        grupo = texto(fonte["grupo"])
        texto(fonte["titular"])
        url_publica(fonte["evidencia_autorizacao"])
        texto(fonte["revisor"])
        if date.fromisoformat(fonte["data_revisao"]) > date.today():
            raise ValueError("Data de revisão futura")
        url = url_publica(fonte["url"])
        if identificador in ids or url in urls:
            raise ValueError("Fonte duplicada: " + identificador)
        ids.add(identificador)
        urls.add(url)
        logo = ""
        if fonte.get("logo_url"):
            if fonte.get("logo_autorizada") is not True:
                raise ValueError("Logo sem aprovação: " + identificador)
            url_publica(fonte["logo_evidencia_autorizacao"])
            logo = ' tvg-logo="' + url_publica(fonte["logo_url"]) + '"'
        linhas.extend([f'#EXTINF:-1 tvg-id="{identificador}" tvg-name="{nome}" group-title="{grupo}"{logo},{nome}', url])
    return "\n".join(linhas) + "\n"

if __name__ == "__main__":
    catalogo = json.loads((RAIZ / "catalogo/fontes.json").read_text(encoding="utf-8"))
    resultado = gerar(catalogo)
    destino = RAIZ / "IPTVBorges.m3u"
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(resultado, encoding="utf-8")
    temporario.replace(destino)
    print("Canais gerados:", resultado.count("#EXTINF:"))
