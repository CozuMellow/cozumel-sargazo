# Sargazo en las playas de Cozumel

Datos públicos que usa la guía **Cozumel Like a Local** (CozuMellow) en su herramienta *Mapa de sargazo*.

- `sargazo.json`: estado del sargazo en 24 playas de Cozumel (de norte a sur), según la observación satelital más reciente.
- `actualizar.py`: programa que genera `sargazo.json` leyendo la página pública de Cozumel del
  [Observatorio Ciudadano del Sargazo](https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/).
  Si la página falla o cambia de formato, no toca `sargazo.json` y avisa.

GitHub Actions ejecuta `actualizar.py` todos los días (6:17 a.m. de Cozumel) y sube el resultado si hay una observación nueva.

## Crédito y licencia de los datos

Datos del **Observatorio Ciudadano del Sargazo**, con licencia
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Contiene datos modificados de Copernicus Sentinel-2.

## Formato

```json
{
  "actualizado": "2026-12-06",
  "revisado": "2026-12-09T01:40:29Z",
  "fuente": "Observatorio Ciudadano del Sargazo",
  "url": "https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/",
  "licencia": "CC BY 4.0 · Contiene datos modificados de Copernicus Sentinel-2",
  "obs": [["Punta Molas", 20.5897, -86.7239, "moderate", 24, [[-86.7411, 20.5484], [-86.7418, 20.5489]]]],
  "area": 211433, "area_prev": 50600, "prev": "2026-12-01", "proxima": "2026-12-11",
  "cambio": {"clear": 10, "low": 4, "moderate": 0, "high": 0, "critical": 0, "marea-marron": 0, "unobservable": -14},
  "resumen": {"es": ["Cambios desde el 1 dic", ["Desde nuestra observación anterior… ", ["moderate", "Ixpalbarco"], "…"]], "en": ["…", ["…"]]},
  "hoy": {"es": ["¿Cómo están las playas de Cozumel hoy?", ["En la pasada satelital… ", ["clear", "Punta Sur (Cozumel)"], "…"]], "en": ["…", ["…"]]}
}
```

- `actualizado`: fecha de la observación satelital. `revisado`: cuándo se leyó la página.
- Cada playa: `[nombre, latitud, longitud, estado, % de la costa con sargazo, trazo]`.
  El trazo es el tramo de costa de la playa, simplificado, como `[[longitud, latitud], ...]` (para dibujarlo en el mapa).
- Estados: `clear` sin sargazo, `low` bajo, `moderate` moderado, `high` abundante, `critical` excesivo,
  `marea-marron` marea marrón, `unobservable` sin dato (nubes).
- Opcionales (solo si la página los trae):
  - `area`: m² de sargazo detectado; `area_prev` y `prev`: área y fecha del reporte anterior.
  - `proxima`: fecha estimada de la próxima actualización.
  - `cambio`: diferencia de playas por estado contra el reporte anterior.
  - `resumen` y `hoy`: textos «Cambios desde…» y «¿Cómo están las playas de Cozumel hoy?», en español e inglés.
    Formato `[título, [texto o [estado, playa], ...]]`: las playas van marcadas con su estado para pintarlas de su color.
