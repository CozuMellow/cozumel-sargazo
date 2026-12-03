# Sargazo en las playas de Cozumel

Datos públicos que usa la guía **Cozumel Like a Local** (CozuMellow) en su herramienta *Mapa de sargazo*.

- `sargazo.json`: estado del sargazo en 24 playas de Cozumel (de norte a sur), según la observación satelital más reciente.
- `actualizar.py`: programa que genera `sargazo.json` leyendo la página pública de Cozumel del
  [Observatorio Ciudadano del Sargazo](https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/).
  Si la página falla o cambia de formato, no toca `sargazo.json` y avisa.

Una tarea programada de Claude ejecuta `actualizar.py` todos los días y sube el resultado si hay una observación nueva.

## Crédito y licencia de los datos

Datos del **Observatorio Ciudadano del Sargazo**, con licencia
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Contiene datos modificados de Copernicus Sentinel-2.

## Formato

```json
{
  "actualizado": "2026-11-26",
  "revisado": "2026-12-03T09:49:45Z",
  "fuente": "Observatorio Ciudadano del Sargazo",
  "url": "https://observatoriosargazo.com/caribe-mexicano/sargazo-cozumel/",
  "licencia": "CC BY 4.0 · Contiene datos modificados de Copernicus Sentinel-2",
  "obs": [["Punta Molas", 20.5897, -86.7239, "moderate", 24]]
}
```

- `actualizado`: fecha de la observación satelital. `revisado`: cuándo se leyó la página.
- Cada playa: `[nombre, latitud, longitud, estado, % de la costa con sargazo]`.
- Estados: `clear` sin sargazo, `low` bajo, `moderate` moderado, `high` abundante, `critical` excesivo,
  `marea-marron` marea marrón, `unobservable` sin dato (nubes).

## Tipo de cambio de casa de cambio (`cambio.json`)

`actualizar_cambio.py` guarda el tipo de cambio de **Divisas San Jorge** (casa de cambio) en su
sucursal más cercana a Cozumel, tal como lo muestra su página sanjorgecc.com.mx. El convertidor de
la guía lo usa como tipo de cambio principal ("compra": pesos que te dan por cada dólar) y muestra
también el bancario como referencia. Lo actualiza la misma tarea diaria del sargazo.
