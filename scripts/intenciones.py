"""Lee de Vatican News las intenciones del Papa y actualiza intenciones.json."""
import datetime, json, os, pathlib, re, sys, urllib.request
from html.parser import HTMLParser

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
ARCHIVO = pathlib.Path("intenciones.json")
BASE = ("https://www.vaticannews.va/es/papa/news/{}/"
        "las-intenciones-de-oracion-del-papa-leon-xiv-para-el-ano-{}.html")

class Texto(HTMLParser):
    def __init__(self):
        super().__init__()
        self.t = []
    def handle_starttag(self, tag, attrs):
        if tag in ("p", "br", "div", "h1", "h2", "h3", "li"):
            self.t.append("\n")
    handle_endtag = lambda self, tag: self.handle_starttag(tag, None)
    def handle_data(self, d):
        self.t.append(d)

def extraer(html, anio):
    lector = Texto()
    lector.feed(html)
    lineas = [" ".join(x.split()) for x in "".join(lector.t).split("\n")]
    lineas = [x for x in lineas if x]
    meses = {}
    for i, linea in enumerate(lineas[:-1]):
        if linea.lower() in MESES:
            m = re.match(r"(Por .+?)\.\s*(Oremos .+)", lineas[i + 1])
            if m:
                meses[f"{anio}-{MESES.index(linea.lower()) + 1:02d}"] = {"titulo": m[1], "oracion": m[2]}
    return meses

def bajar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return r.read().decode("utf-8")

def main():
    datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    hoy = datetime.date.today()
    manual = os.getenv("URL_MANUAL")
    anio_manual = os.getenv("ANIO_MANUAL")
    for anio in ([int(anio_manual)] if manual else [hoy.year, hoy.year + 1]):
        urls = [manual] if manual else [BASE.format(c, anio) for c in
                (f"{anio-1}-12", f"{anio-1}-01", f"{anio-1}-02", f"{anio}-01")]
        for url in urls:
            try:
                meses = extraer(bajar(url), anio)
            except Exception as e:
                print(f"No se pudo leer {url}: {e}")
                continue
            if len(meses) == 12:  # solo se guarda un año completo
                datos["meses"].update(meses)
                print(f"{anio}: actualizado desde {url}")
                break
            print(f"{url}: solo {len(meses)} meses, no se guarda")
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    siguiente = (hoy.replace(day=1) + datetime.timedelta(days=32))
    faltan = [f"{d:%Y-%m}" for d in (hoy, siguiente) if f"{d:%Y-%m}" not in datos["meses"]]
    if faltan:
        sys.exit(f"Faltan intenciones: {faltan}. Ejecutar a mano con la URL del artículo.")

if __name__ == "__main__":
    main()
