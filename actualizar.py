#!/usr/bin/env python3
"""Sargazo en las playas de Cozumel (se guarda en sargazo.json para la guía Cozumel Like a Local).

Fuente: Observatorio Ciudadano del Sargazo (https://observatoriosargazo.com), que analiza imágenes del
satélite Copernicus Sentinel-2. Sus datos tienen licencia CC BY 4.0: hay que dar crédito, y la guía lo hace.
Se lee la página pública de Cozumel una vez al día (su robots.txt la permite; no se usa su /api/).

Formato de sargazo.json:
  {"actualizado": "AAAA-MM-DD"  (fecha de la observación satelital),
   "revisado": "AAAA-MM-DDTHH:MM:SSZ"  (cuándo se leyó la página),
   "fuente": ..., "url": ..., "licencia": "CC BY 4.0",
   "obs": [[nombre, lat, lon, estado, porcentaje de costa con sargazo o null, trazo], ...]}  (de norte a sur)
   trazo: contorno simplificado del tramo de costa de la playa [[lon, lat], ...] (para dibujarlo en el mapa)
  Opcionales (si la página los trae): "area" m² de sargazo detectado, "area_prev" y "prev" (reporte anterior),
   "cambio" {estado: diferencia de playas contra el reporte anterior}, "proxima" fecha estimada del próximo reporte,
   "resumen" {"es"|"en": [título, [texto o [estado, playa], ...]]}  ("Cambios desde el 1 dic: …"),
   "hoy" mismo formato que resumen ("¿Cómo están las playas de Cozumel hoy?: …").
  estado: clear (sin sargazo), low (bajo), moderate (moderado), high (abundante), critical (excesivo),
          marea-marron (marea marrón), unobservable (nubes, sin dato)

Uso: python3 -I actualizar.py [pagina.html]   (si la página falla o cambia de formato, no toca sargazo.json y avisa)
"""
import datetime, html, json, re, sys, urllib.request

URL = "https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/"
URL_EN = "https://observatoriosargazo.com/en/caribe-mexicano/sargazo-cozumel/"
ESTADOS = {"clear", "low", "moderate", "high", "critical", "marea-marron", "unobservable"}


def simplifica(pts, tol):
    """Douglas-Peucker sobre [[lon, lat], ...]."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = (dx * dx + dy * dy) ** .5 or 1e-12
    dmax, k = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * (pts[i][0] - a[0]) - dx * (pts[i][1] - a[1])) / n
        if d > dmax:
            dmax, k = d, i
    if dmax <= tol:
        return [a, b]
    return simplifica(pts[:k + 1], tol)[:-1] + simplifica(pts[k:], tol)


def trazos(snap):
    """beachId -> contorno simplificado del polígono más grande de esa playa."""
    out = {}
    for f in ((snap.get("beachPolygons") or {}).get("features") or []):
        g = f.get("geometry") or {}
        polys = g.get("coordinates") or []
        if g.get("type") == "Polygon":
            polys = [polys]
        anillos = [p[0] for p in polys if p and p[0]]
        if not anillos:
            continue
        r = max(anillos, key=len)
        if len(r) > 2 and r[0] == r[-1]:
            r = r[:-1]
        # El polígono es una franja de costa: se toma un lado, entre sus dos puntos más alejados.
        n = len(r)
        i, j = max(((a, b) for a in range(n) for b in range(a + 1, n)),
                   key=lambda q: (r[q[0]][0] - r[q[1]][0]) ** 2 + (r[q[0]][1] - r[q[1]][1]) ** 2, default=(0, n - 1))
        lado = r[i:j + 1]
        out[(f.get("properties") or {}).get("beachId")] = [[round(x, 4), round(y, 4)] for x, y in simplifica(lado, .0003)]
    return out


def extras(s, hoy):
    """Datos opcionales del texto de la página; si algo no está, simplemente no se guarda."""
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S))))
    num = lambda x: int(re.sub(r"[^0-9]", "", x))
    d = {}
    m = re.search(r"Se detectaron ([0-9.,]+) m²", t) or re.search(r"([0-9.,]+) m² de sargazo detectado", t)
    if m:
        d["area"] = num(m.group(1))
    m = re.search(r"Anterior \((\d{1,2}) (\w{3})\w*\) ([0-9.,]+) m²", t)
    if m:
        d["area_prev"] = num(m.group(3))
    m = re.search(r"Próxima actualización: (en (\d+) días?|mañana|hoy)", t)
    if m:
        n = int(m.group(2)) if m.group(2) else (1 if m.group(1) == "mañana" else 0)
        d["proxima"] = (hoy + datetime.timedelta(days=n)).isoformat()
    nombres = {"clear": "Sin sargazo", "low": "Bajo", "moderate": "Moderado", "high": "Abundante",
               "critical": "Excesivo", "marea-marron": "Marea marrón", "unobservable": "Inobservable"}
    cam = {}
    for k, n in nombres.items():
        m = re.search(n + r" (\d+) (\d+) % [↑↓—–-] ([+−-]?\d+)", t)
        if m:
            cam[k] = int(m.group(3).replace("−", "-"))
    if len(cam) == len(nombres):
        d["cambio"] = cam
    r = resumen(s)
    if r:
        d["resumen"] = {"es": r}
    r = resumen(s, HOY)
    if r:
        d["hoy"] = {"es": r}
    return d


CAMBIOS = r'class="zone-changes-surface[^"]*">\s*<h3>(.*?)</h3>\s*<p[^>]*>(.*?)</p>'
HOY = r'<h2 id="summary-h"[^>]*>(.*?)</h2>\s*<p[^>]*>(.*?)</p>'


def resumen(s, patron=CAMBIOS):
    """Bloque de texto («Cambios desde…» o «¿Cómo están las playas hoy?»): título y párrafo,
    con las playas marcadas por su estado."""
    m = re.search(patron, s, re.S)
    if not m:
        return None
    limpio = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x)))
    partes = []
    for txt, sev, nom in re.findall(r'([^<]*)(?:<a[^>]*data-severity="([\w-]+)"[^>]*>(.*?)</a>)?', m.group(2)):
        if txt:
            partes.append(limpio(txt))
        if nom:
            partes.append([sev if sev in ESTADOS else "unobservable", limpio(nom)])
    return [limpio(m.group(1)).strip(), partes] if partes else None


def fecha_prev(s, actual):
    """Fecha del reporte anterior: el «Anterior (1 dic)» de la página, con el año del reporte actual."""
    m = re.search(r'<dt>(?:Anterior|Previous)<br><small>\(([^)]*)\)</small>', s)
    if not m:
        return None
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    d = re.search(r"(\d{1,2}) (\w{3})", m.group(1))
    if not d or d.group(2).lower() not in meses:
        return None
    f = datetime.date(actual.year, meses.index(d.group(2).lower()) + 1, int(d.group(1)))
    return (f.replace(year=f.year - 1) if f > actual else f).isoformat()


def leer(url=URL):
    req = urllib.request.Request(url, headers={"User-Agent": "CozumelLikeALocal-guia/1.0 (actualizacion diaria)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    try:
        s = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else leer()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"AVISO: no se pudo leer {URL}: {e}; sargazo.json no cambió")
    m = re.search(r'<script type="application/json" id="listing-snapshot">(.*?)</script>', s, re.S)
    f = re.search(r'Reporte del\s*<time[^>]*datetime="(\d{4}-\d{2}-\d{2})"', s) or re.search(r'datetime="(\d{4}-\d{2}-\d{2})"', s)
    if not m or not f:
        sys.exit("AVISO: la página cambió de formato (no encontré los datos o la fecha); sargazo.json no cambió")
    snap = json.loads(m.group(1))
    playas = snap.get("beaches", [])
    tr = trazos(snap)
    # Porcentaje de costa con sargazo: viene en las tarjetas de la lista HTML (nombre -> data-coverage).
    cob = {}
    for nom, c in re.findall(r'class="place-card-name">([^<]+)</h3>\s*<div class="sat-severity-bar"[^>]*data-coverage="([0-9.]+)"', s):
        cob.setdefault(html.unescape(nom).strip(), round(float(c) * 100))
    pct = [cob.get(html.unescape((b.get("name") or {}).get("es") or "").strip()) for b in playas]
    obs = []
    for b, p in zip(playas, pct):
        est = b.get("status")
        if est not in ESTADOS or not isinstance(b.get("lat"), (int, float)):
            print(f"AVISO: estado o coordenadas raros en {b.get('name')}: {est}")
            est = est if est in ESTADOS else "unobservable"
        nom = (b.get("name") or {}).get("es") or b.get("id")
        obs.append([html.unescape(nom), round(b["lat"], 5), round(b["lon"], 5), est, p, tr.get(b.get("id"))])
    if len(obs) < 10:
        sys.exit(f"AVISO: solo {len(obs)} playas (se esperaban ~24); sargazo.json no cambió")
    obs.sort(key=lambda o: -o[1])
    ahora = datetime.datetime.now(datetime.timezone.utc)
    datos = {
        "actualizado": f.group(1),
        "revisado": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuente": "Observatorio Ciudadano del Sargazo",
        "url": URL,
        "licencia": "CC BY 4.0 · Contiene datos modificados de Copernicus Sentinel-2",
        "obs": obs,
    }
    try:
        datos.update(extras(s, (ahora - datetime.timedelta(hours=5)).date()))  # fecha de Cozumel (UTC-5)
    except Exception as e:  # noqa: BLE001
        print(f"AVISO: no pude leer los datos opcionales: {e}")
    try:
        fp = fecha_prev(s, datetime.date.fromisoformat(datos["actualizado"]))
        if fp:
            datos["prev"] = fp
        s_en = open(sys.argv[2], encoding="utf-8").read() if len(sys.argv) > 2 else leer(URL_EN)
        for k, pat in (("resumen", CAMBIOS), ("hoy", HOY)):
            r = resumen(s_en, pat)
            if r and k in datos:
                datos[k]["en"] = r
    except Exception as e:  # noqa: BLE001
        print(f"AVISO: no pude leer el resumen en inglés: {e}")
    with open("sargazo.json", "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, separators=(",", ":"))
    cuenta = {}
    for o in obs:
        cuenta[o[3]] = cuenta.get(o[3], 0) + 1
    print(f"sargazo.json guardado: observación del {datos['actualizado']}, {len(obs)} playas: "
          + ", ".join(f"{k} {v}" for k, v in sorted(cuenta.items())))


if __name__ == "__main__":
    main()
