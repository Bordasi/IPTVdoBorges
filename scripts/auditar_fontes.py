"""Auditoria de alcance HTTP de fontes aprovadas; não testa reprodução."""
import json
import time
import statistics
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from gerar_playlist import RAIZ, gerar

class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def consultar(url):
    inicio = time.monotonic()
    try:
        with build_opener(SemRedirecionamento()).open(
            Request(url, headers={"User-Agent": "IPTVdoBorges-Auditoria/1.0"}), timeout=8
        ) as resposta:
            amostra = resposta.read(4096)
            codigo = resposta.status
            tipo = resposta.headers.get("Content-Type", "")
            status = "acessivel" if 200 <= codigo < 300 and amostra else "inconclusivo"
            return {"status": status, "http": codigo, "tipo": tipo,
                    "hls_indicio": amostra.lstrip().startswith(b"#EXTM3U"),
                    "ms": round((time.monotonic()-inicio)*1000)}
    except HTTPError as erro:
        codigo = erro.code
        status = "restrito" if codigo in (401, 403, 451) else "inconclusivo" if 300 <= codigo < 400 or codigo == 429 else "falha_http"
        return {"status": status, "http": codigo, "ms": round((time.monotonic()-inicio)*1000)}
    except (URLError, OSError, ValueError):
        return {"status": "falha_conexao", "ms": round((time.monotonic()-inicio)*1000)}

def classificar(amostras):
    total = len(amostras)
    if not total:
        return "sem_historico"
    if total < 5:
        return "amostra_insuficiente"
    taxa = sum(a["status"] == "acessivel" for a in amostras) / total
    return "regular" if taxa >= .9 else "intermitente" if taxa >= .5 else "baixa_disponibilidade"

def executar():
    catalogo = json.loads((RAIZ / "catalogo/fontes.json").read_text(encoding="utf-8"))
    gerar(catalogo)  # Valida cadastro antes de consultar a rede.
    pasta = RAIZ / "relatorios"
    pasta.mkdir(exist_ok=True)
    arquivo = pasta / "historico.json"
    historico = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else []
    agora = datetime.now(timezone.utc).isoformat()
    resultados = []
    for fonte in catalogo["fontes"]:
        if fonte.get("status") != "aprovada":
            continue
        identificador = fonte["id"]
        resultado = {"id": identificador, "data": agora, **consultar(fonte["url"])}
        historico.append(resultado)
        amostras = [a for a in historico if a["id"] == identificador][-30:]
        resultados.append({**resultado, "amostras": len(amostras),
                           "estabilidade_http": classificar(amostras)})
        time.sleep(.5)
    relatorio = {"data": agora, "total": len(resultados),
                 "acessiveis": sum(r["status"] == "acessivel" for r in resultados),
                 "mediana_ms": statistics.median(r["ms"] for r in resultados if r["status"] == "acessivel") if any(r["status"] == "acessivel" for r in resultados) else None,
                 "resultados": resultados}
    for destino, dados in [(arquivo, historico), (pasta / "auditoria.json", relatorio)]:
        temporario = destino.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        temporario.replace(destino)
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    executar()
