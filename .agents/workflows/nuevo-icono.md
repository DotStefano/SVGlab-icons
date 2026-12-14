---
description: Crear uno o varios iconos nuevos con el estilo de SVGlab-icons y añadirlos al catálogo
---

1. Pregunta (si no está claro) qué icono(s) crear y en qué carpeta/categoría van.
2. Lee @STYLE.md y @docs/style/palette.json.
3. Abre 2–3 iconos de referencia del mismo tipo (tabla de STYLE.md) y mira
   `docs/style/referencias.png`. Anota la familia de color que vas a usar.
4. Comprueba que no exista ya un icono equivalente: busca el nombre y sinónimos en
   `docs/catalog.json`. Si existe, propón mejorarlo en vez de duplicarlo.
5. Dibuja el SVG a mano (paths, no imágenes) en `<Categoria>/<Nombre_descriptivo>.svg`
   siguiendo la guía: lienzo 160, margen 8, contorno 1.4 del tono oscuro, degradados,
   brillo blanco, grupos con nombre, ids con prefijo único.
6. Ejecuta `python3 scripts/check_style.py <Categoria>/<Nombre>.svg` y corrige hasta
   que pase. No modifiques las reglas ni la paleta.
7. Ejecuta `python3 scripts/build_catalog.py`. Si informa de errores, corrígelos.
8. Edita en `docs/catalog.json` el título (en español, legible) y las etiquetas de
   búsqueda del icono nuevo, y vuelve a ejecutar `python3 scripts/build_catalog.py`.
9. Muéstrame el icono renderizado junto a 3 iconos de su categoría para revisarlo
   antes de hacer commit.
