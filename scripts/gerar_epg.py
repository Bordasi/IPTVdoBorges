"""Gera XMLTV a partir de programação autorizada e cadastrada localmente."""
import json
import xml.etree.ElementTree as ET
from datetime import datetime
from gerar_playlist import RAIZ, gerar, texto, url_publica

def horario(valor):
    data = datetime.fromisoformat(valor)
    if data.utcoffset() is None:
        raise ValueError("Horário precisa de fuso explícito")
    return data

def gerar_xml(catalogo, programacao):
    gerar(catalogo)
    raiz = ET.Element("tv", {"generator-info-name": "IPTVdoBorges"})
    canais = {f["id"]: f for f in catalogo["fontes"] if f.get("status") == "aprovada"}
    for identificador, fonte in sorted(canais.items()):
        canal = ET.SubElement(raiz, "channel", {"id": identificador})
        ET.SubElement(canal, "display-name").text = fonte["nome"]
        if fonte.get("logo_url"):
            ET.SubElement(canal, "icon", {"src": url_publica(fonte["logo_url"])})
    eventos = []
    for programa in programacao["programas"]:
        if programa.get("status") != "aprovada":
            continue
        identificador = programa["canal_id"]
        if identificador not in canais:
            raise ValueError("Programação sem canal aprovado")
        url_publica(programa["evidencia_autorizacao"])
        inicio, fim = horario(programa["inicio"]), horario(programa["fim"])
        if fim <= inicio:
            raise ValueError("Intervalo inválido")
        eventos.append((identificador, inicio, fim, programa))
    ultimo = {}
    for identificador, inicio, fim, programa in sorted(eventos, key=lambda e: (e[0], e[1])):
        if identificador in ultimo and inicio < ultimo[identificador]:
            raise ValueError("Programação sobreposta: " + identificador)
        ultimo[identificador] = fim
        item = ET.SubElement(raiz, "programme", {"channel": identificador,
            "start": inicio.strftime("%Y%m%d%H%M%S %z"), "stop": fim.strftime("%Y%m%d%H%M%S %z")})
        ET.SubElement(item, "title", {"lang": "pt"}).text = texto(programa["titulo"])
        if programa.get("descricao"):
            ET.SubElement(item, "desc", {"lang": "pt"}).text = texto(programa["descricao"])
    ET.indent(raiz)
    return ET.ElementTree(raiz)

if __name__ == "__main__":
    catalogo = json.loads((RAIZ / "catalogo/fontes.json").read_text(encoding="utf-8"))
    programacao = json.loads((RAIZ / "catalogo/programacao.json").read_text(encoding="utf-8"))
    arvore = gerar_xml(catalogo, programacao)
    destino = RAIZ / "epg.xml"
    temporario = destino.with_suffix(".tmp")
    arvore.write(temporario, encoding="utf-8", xml_declaration=True)
    temporario.replace(destino)
