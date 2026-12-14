# Instrucciones para agentes (Antigravity, etc.) — SVGlab-icons

Este repositorio es una colección abierta de iconos científicos SVG editables. Cuando
crees o edites iconos para Stefano, sigue la guía de estilo recomendada: @STYLE.md
(es una recomendación para mantener la coherencia, no un requisito para aportar).

## Reglas que siempre aplican

1. Antes de dibujar, lee 2–3 iconos de referencia del mismo tipo (tabla al inicio de
   STYLE.md) y mira `docs/style/referencias.png`. Imita su construcción: degradados,
   grosor de línea, contorno del tono oscuro de la familia, brillo blanco.
2. Lienzo `0 0 160 160`, margen 8, dibujo centrado. Objetos alargados: lado mayor 160.
3. Contorno 1.4 (detalles 0.8–1.2), puntas y uniones redondeadas. Nunca negro puro.
4. Solo colores de `docs/style/palette.json` (1–3 familias por icono).
5. Sin sombras ni filtros (`<filter>`, `feDropShadow`, `feGaussianBlur`). El volumen se
   hace con degradados lineales o radiales y un único punto de luz arriba a la izquierda.
6. Sin texto, salvo en `Quimica/` y `Graficos_y_Simbolos/`. Nunca `paint-order`.
7. Sin `<script>`, sin `<image>` raster, sin enlaces externos.
8. `id` de degradados únicos en todo el repo: prefijo con el nombre del icono.
9. Grupos con nombre (`<g id="tapa">`, `<g id="nucleo">`) para poder recolorear y animar.
10. Nombre de archivo descriptivo en español, solo letras, números y `_`.
11. No inventes variantes numeradas (`Icono1`, `Icono2`…) ni copias recoloreadas.

## Al terminar cualquier cambio de iconos

```bash
python3 scripts/check_style.py <archivos nuevos o cambiados>
python3 scripts/build_catalog.py
```

Si `check_style.py` avisa de algo en un icono que estás creando, corrígelo en el SVG
en vez de cambiar las reglas o la paleta. `build_catalog.py` sí es obligatorio: sus
errores (XML inválido, scripts, ids repetidos) impiden publicar. Para crear iconos usa el flujo `/nuevo-icono`.

No edites `index.html` ni las listas del README a mano: los genera `build_catalog.py`.
Los títulos y etiquetas de búsqueda están en `docs/catalog.json`.
