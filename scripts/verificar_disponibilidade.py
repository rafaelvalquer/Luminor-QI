import json
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
base = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP"

resultados = []
for ano in list(range(2000, 2027)):
    url = base.format(ano=ano)
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "LuminorQI/1.0"})
        r = urllib.request.urlopen(req, timeout=15, context=ctx)
        resultados.append({"ano": ano, "status": r.status, "bytes": r.headers.get("Content-Length"),
                           "ct": r.headers.get("Content-Type")})
    except Exception as e:  # noqa: BLE001
        resultados.append({"ano": ano, "status": "ERR", "erro": f"{type(e).__name__}: {e}"})

print(json.dumps(resultados, indent=1, ensure_ascii=False))
