# Trabajo de Fin de Asignatura — Policía Urbana Aérea

Caso de estudio: **El Fraile (Arona, Tenerife)** · Auditoría automatizada de edificaciones no registradas en *Suelo Rústico* combinando GIS determinístico, **DINOv2 + SAM 2.1**, filtro espectral **HSV** y verificación contextual con **VLM (Gemini 3.5 Flash-Lite vs. Qwen2.5-VL local)**.

- **[Informe Final Completo (PDF)](casos/Informe_Final_Policia_Aerea_del_Suelo.pdf)** *(Expansión urbana GEE 2017–2025, Doble Flujo Directo + Inverso, 18 EENNPP, Registro Oficial CEE y Anexos I–IV)*
- **[Abrir Mapa Interactivo (Leaflet)](map.html)** *(orto GRAFCAN, capas por clase, popups con razonamiento y tarjeta dual-view)*
- **[Volver al índice principal](../../index.md)** · **[Código fuente (`QGIS-testing`)](https://github.com/canarionyc/QGIS-testing/tree/main/QGIS_projects/urban_aerial_police)**

---

## Dosieres Individuales de Casos Verificados en EENNPP (PDF)

| Caso | Flujo | Espacio Natural (ENP) | Ref. Catastral | Año | CEE Oficial | Dosier PDF |
| :--- | :--- | :--- | :--- |---:|:---|:---|
| **Hacienda Lomo Cardón / Vrbo** | Ambos | Barranco del Infierno (`SRPN`) | `38001A00400128` | 1988 | NO (0) | [Descargar PDF](casos/01_38001A00400128_Barranco_del_Infierno.pdf) |
| **Casa Martin (Booking.com)** | Inverso | Montaña de Guaza (`SRPA-1`, borde) | `38006A00200020` | 1995 | NO (0) | [Descargar PDF](casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf) |
| **Tenplata / Templata** | Inverso | Barranco de Erques (`SRPN`) | `38001A01100082` | 2002 | NO (0) *(P.96: G)* | [Descargar PDF](casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf) |
| **Villa Diana (Lomo Cardón)** | Directo | Barranco del Infierno (`SRPN`) | `38001A00400123` | 1987 | NO (0) | [Descargar PDF](casos/02_38001A00400123_Barranco_del_Infierno.pdf) |
| **Ampliación sin catastrar (358 m²)** | Directo | Montaña de Guaza (`SRPN-1`) | `38006A00200016` | 1990 | NO (0) | [Descargar PDF](casos/04_38006A00200016_Montana_de_Guaza.pdf) |
| **Finca residencial con piscina** | Directo | Barranco de Erques (`SRPN`) | `38001A01100074` | 1993 | NO (0) | [Descargar PDF](casos/03_38001A01100074_Barranco_de_Erques.pdf) |
| **Resumen Corredor 18 EENNPP** | Inverso | 18 EENNPP costeros (Sur y Oeste) | — | — | 8/8 sin CEE | [Descargar PDF](casos/Informe_Corredor_18_EENNPP.pdf) |
| **Piloto Barranco de Erques** | Inverso | Barranco de Erques (`T-30`) | — | — | Verificado | [Descargar PDF](casos/Informe_Piloto_Barranco_de_Erques.pdf) |

---

![Mapa PoC El Fraile](img/poc_el_fraile.jpg)

---

## 1. Estado del Pipeline

| Fase | Tecnología | Estado | Resultado clave |
| :--- | :--- | :--- | :--- |
| **Stage 0** | PGO Arona 1994 (`SIPU 2.1`) × Catastro INSPIRE `38006` | Completo | `3,065` edificios en `SR*` (`80%` residenciales); `296` en `SRPA-1` (AOI El Fraile) |
| **Stage 1** | Caché local en rejilla métrica + VRT en cascada (`OrtoUrb` → `OrtoExpress`) | Completo | `84` teselas `256×256 m` (`0.125 m/px`), COG `86.9 MB`, `0.1 s` en caché |
| **Stage 2** | `DINOv2-large` (PU probe) + `SAM 2.1` + splitting de clústeres | Completo | `ROC-AUC = 0.9995`; `191` (`strict_p90`), `566` (`balanced_p80`), `1,157` (`loose_p65`) |
| **Stage 3** | Tarjetas dual-view + filtro HSV piscinas + VLM 3 clases (6-shot) | Completo | **`67` viviendas**, **`61` almacenes**, **`63` FPs filtrados** (`74.3 s` en Gemini) |

---

## 2. Resultados El Fraile (`strict_p90` + Gemini v3)

| Clase | Polígonos | Superficie (`m²`) | Mediana (`m²`) | Con piscina/jacuzzi `25 m` (`>=2.5 m²`) |
| :--- | ---: | ---: | ---: | ---: |
| **`vivienda`** | **`67`** | `13,519.5` | `158.3` | **`40` (`59.7%`)** |
| **`almacen_o_cobertizo`** | **`61`** | `6,844.4` | `64.2` | **`8` (`13.1%`)** |
| **`no_edificacion_fp`** | **`63`** | `7,853.7` | `48.7` | `17` *(incl. `5` piscinas HSV)* |

- **Separación por piscina/jacuzzi (`25 m`):** **`4.5×`** más frecuente en `vivienda` (`59.7%`) que en `almacen_o_cobertizo` (`13.1%`), validando el uso de piscinas pequeñas (`2–3 m`) como pista contextual sin generar falsas viviendas.
- **Desglose por zonificación (`vivienda`):** `SRPA-1` = **`61`**, `SRPT` = **`5`**, `SRPI` = **`1`**.
- **Foco principal sin catastrar:** parcela `38006A00400280` (camping/bungalows al NO), con **`32` viviendas (`4,150.1 m²`)** recuperadas tras corregir el filtrado de clústeres densos (`>1,500 m²`).

---

## 3. Comparativa VLM: Local (RTX 5070) vs. Gemini API

| Modelo | Setup | Tiempo | Precisión / Acuerdo |
| :--- | :--- | ---: | :--- |
| `Qwen2.5-VL-3B` (v1) | Español, 1 vista, 6 clases | `6m 24s` | Sobredetectó `139` viviendas (`18.3%` FP kill) |
| `Qwen2.5-VL-7B` 4-bit (v3) | Inglés, dual-view, 6-shot | `~16 s/card` | `60.0%` acuerdo 3 clases / `81.4%` binario (`N=70`) |
| **`Gemini 3.5 Flash-Lite` (v3)** | Inglés, dual-view, 6-shot | **`74.3 s` (191)** | **`10/10`** en benchmark visual verificado |

### Casos clave verificados (saltar directo desde el [mapa](map.html))

- **`ID 168`** (`31.7 m²`, `38006A00400431`): contenedor/almacén rodeado de acopios y naves → **`almacen_o_cobertizo`** *(v1 3B lo marcó como vivienda)*.
- **`ID 93`** (`253.8 m²`, `38006A00400306`): cubierta plana pintada de verde (`49.9%`) + piscina circular de `5.6 m²` en `25 m` → **`vivienda`**.
- **`ID 26`** (`105.5 m²`, `38006A00400280`): bungalow con cubierta de teja + porche verde + coche → **`vivienda`**.
- **`ID 14`** (`167.1 m²`, `38006A00400455`): patio/jardín abierto entre dos chalets → **`no_edificacion_fp`**.
- **`ID 128`** (`147.6 m²`): patio con sombrilla blanca y palmeras → **`no_edificacion_fp`**.
- **`ID 88`** (`20.1 m²`): cubierta metálica tipo garaje/canopy sobre pista agrícola → **`almacen_o_cobertizo`**.

---

## 4. Próximos Pasos & Reutilización del Mapa

1. Ejecutar Stage 3 sobre **`balanced_p80`** (`566` detecciones) para capturar anexos menores.
2. Escalar a **Granadilla de Abona** (servidumbres aeronáuticas del aeropuerto Tenerife Sur + Montaña Roja ENP).
3. El mapa [`map.html`](map.html) es **100% reutilizable**: lee dinámicamente `data/metadata.json`, `data/stage3_detections.geojson` y `data/stage0_catastro_sr.geojson`, generados con `src/export_web_progress.py`.
