#!/usr/bin/env python3
"""Sargazo en las playas de Cozumel (se guarda en sargazo.json para la guía Cozumel Like a Local).

Fuente: Observatorio Ciudadano del Sargazo (https://observatoriosargazo.com), que analiza imágenes del
satélite Copernicus Sentinel-2. Sus datos tienen licencia CC BY 4.0: hay que dar crédito, y la guía lo hace.
Se lee la página pública de Cozumel una vez al día (su robots.txt la permite; no se usa su /api/).

Formato de sargazo.json:
  {"actualizado": "AAAA-MM-DD"  (fecha de la observación satelital),
   "revisado": "AAAA-MM-DDTHH:MM:SSZ"  (cuándo se leyó la página),
   "fuente": ..., "url": ..., "licencia": "CC BY 4.0",
   "obs": [[nombre, lat, lon, estado, porcentaje de costa con sargazo o null], ...]}  (de norte a sur)
  estado: clear (sin sargazo), low (bajo), moderate (moderado), high (abundante), critical (excesivo),
          marea-marron (marea marrón), unobservable (nubes, sin dato)

Uso: python3 -I actualizar.py   (si la página falla o cambia de formato, no toca sargazo.json y avisa)
"""
import datetime, html, json, re, sys, urllib.request

URL = "https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/"
ESTADOS = {"clear", "low", "moderate", "high", "critical", "marea-marron", "unobservable"}


def leer():
    req = urllib.request.Request(URL, headers={"User-Agent": "CozumelLikeALocal-guia/1.0 (actualizacion diaria)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    try:
        s = leer()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"AVISO: no se pudo leer {URL}: {e}; sargazo.json no cambió")
    m = re.search(r'<script type="application/json" id="listing-snapshot">(.*?)</script>', s, re.S)
    f = re.search(r'Reporte del\s*<time[^>]*datetime="(\d{4}-\d{2}-\d{2})"', s) or re.search(r'datetime="(\d{4}-\d{2}-\d{2})"', s)
    if not m or not f:
        sys.exit("AVISO: la página cambió de formato (no encontré los datos o la fecha); sargazo.json no cambió")
    playas = json.loads(m.group(1)).get("beaches", [])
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
        obs.append([html.unescape(nom), round(b["lat"], 5), round(b["lon"], 5), est, p])
    if len(obs) < 10:
        sys.exit(f"AVISO: solo {len(obs)} playas (se esperaban ~24); sargazo.json no cambió")
    obs.sort(key=lambda o: -o[1])
    datos = {
        "actualizado": f.group(1),
        "revisado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuente": "Observatorio Ciudadano del Sargazo",
        "url": URL,
        "licencia": "CC BY 4.0 · Contiene datos modificados de Copernicus Sentinel-2",
        "obs": obs,
    }
    with open("sargazo.json", "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, separators=(",", ":"))
    cuenta = {}
    for o in obs:
        cuenta[o[3]] = cuenta.get(o[3], 0) + 1
    print(f"sargazo.json guardado: observación del {datos['actualizado']}, {len(obs)} playas: "
          + ", ".join(f"{k} {v}" for k, v in sorted(cuenta.items())))


if __name__ == "__main__":
    main()
