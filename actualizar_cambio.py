#!/usr/bin/env python3
"""Tipo de cambio de Divisas San Jorge (casa de cambio) en su sucursal más cercana a Cozumel.

Lo mismo que hace su página (sanjorgecc.com.mx): distancia.php da la sucursal más cercana a unas
coordenadas y getInfoAjax.php sus precios de compra y venta. Escribe cambio.json:
  {"fuente": ..., "sucursal": "39", "actualizado": "AAAA-MM-DD HH:MM",
   "divisas": {"USD": {"compra": 18.2, "venta": 19.4}, ...}, "revisado": "AAAA-MM-DDTHH:MM"}
"compra" = lo que la casa de cambio te da en pesos por cada dólar que le vendes.
Uso: python3 -I actualizar_cambio.py
"""
import json, sys, urllib.parse, urllib.request, uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = "https://www.sanjorgecc.com.mx/site/"
LAT, LON = 20.5107, -86.9493          # centro de San Miguel de Cozumel
UA = {"User-Agent": "Mozilla/5.0 (CozuMellow guide updater)", "Referer": "https://www.sanjorgecc.com.mx/index.php"}

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

suc = get(f"{BASE}distancia.php?latitude={LAT}&longitude={LON}").strip()
if not suc.isdigit():
    sys.exit(f"distancia.php no devolvió una sucursal: {suc[:80]!r}")

b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"accion\"\r\n\r\n{suc}\r\n--{b}--\r\n").encode()
datos = json.loads(get(BASE + "getInfoAjax.php", body, {"Content-Type": f"multipart/form-data; boundary={b}"}))

divisas, fecha = {}, ""
for d in datos:
    try:
        c, v = float(d["compra"]), float(d["venta"])
    except (KeyError, ValueError, TypeError):
        continue
    if c > 0 and v >= c:
        divisas[d["divisa"]] = {"compra": round(c, 4), "venta": round(v, 4)}
        fecha = max(fecha, d.get("fecha_modifico", ""))
usd = divisas.get("USD")
if not usd or not (10 <= usd["compra"] <= 40) or usd["venta"] - usd["compra"] > 4:
    sys.exit(f"Tipo de cambio del dólar fuera de lo normal: {usd}")

ahora = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%dT%H:%M")
salida = {"fuente": "Divisas San Jorge Casa de Cambio · sanjorgecc.com.mx", "sucursal": suc,
          "actualizado": fecha[:16], "divisas": divisas, "revisado": ahora}
Path(__file__).with_name("cambio.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"San Jorge (sucursal {suc}) {fecha[:16]}: USD compra {usd['compra']} / venta {usd['venta']}")
