# Guía de estilo de SVGlab-icons

Esta guía es una **recomendación** para que los iconos nuevos sean coherentes entre
sí. SVGlab-icons es un repositorio abierto y la diversidad de estilos es bienvenida:
ningún icono se rechaza por no seguirla. `scripts/check_style.py` solo avisa de las
diferencias. Si quieres que un icono encaje con los demás, síguela; las señales de
peligro y los gráficos codificados por color conservan sus colores estándar.

Referencias visuales: [`docs/style/referencias.png`](docs/style/referencias.png).
Antes de dibujar, abre 2–3 iconos de referencia del mismo tipo y copia su manera de
construir (no su forma).

| Tipo de icono | Iconos de referencia |
| --- | --- |
| Material y equipos | `Laboratorio/Matraz_aforado.svg`, `Laboratorio/Cabina_bioseguridad.svg`, `Laboratorio/Tubo_Falcon_pellet.svg`, `Quimica/Mechero_Bunsen.svg` |
| Células y procesos | `Celulas/Macrofago_editable.svg`, `Procesos_inmunes/Fagocitosis.svg`, `Microorganismos/Levadura_gemacion.svg` |
| Moléculas y proteínas | `Moleculas/Enzima_sustrato.svg`, `Anticuerpos/Anticuerpo_IgD.svg`, `Receptores/Canal_ionico.svg` |
| Órganos y anatomía | `Organos_y_Modelos/Cerebro_humano.svg`, `Anatomia_Humana/Colon_intestino_grueso.svg` |
| Orgánulos y microbios | `Membranas/Cuerpo_multivesicular_MVB.svg`, `Especies_y_Modelos/Adenovirus_vector.svg` |
| Gráficos | `Graficos_y_Simbolos/Grafico_barras_error.svg` |

---

## 1. Lienzo

- `viewBox="0 0 160 160"`, `width="160" height="160"`.
- Margen libre de **8** en los cuatro lados: el dibujo ocupa como máximo 144×144.
- Objetos alargados (flechas, ADN horizontal, cadenas): el **lado mayor mide 160** y
  el menor se ajusta a la proporción (p. ej. `0 0 160 48`). Nunca un cuadrado casi vacío.
- El dibujo va centrado y ocupa bien el espacio: un icono pequeño dentro de una caja
  grande rompe la colección.

## 2. Línea

- Contorno principal: **1.4** (rango aceptado 1.2–1.6).
- Detalles internos (crestas, divisiones, marcas): **0.8–1.2**.
- `stroke-linecap="round"` y `stroke-linejoin="round"`.
- El color del contorno es el **tono oscuro de la misma familia** que el relleno.
  Nunca negro puro (`#000000`) y, salvo en gráficos y química, nunca gris neutro
  sobre un objeto de color.

## 3. Color

Paleta cerrada en [`docs/style/palette.json`](docs/style/palette.json). Cada familia
tiene un tono **claro** (fondo/brillo), uno **medio** (relleno principal) y uno
**oscuro** (contorno y detalle).

| Familia | claro | medio | oscuro | Uso típico |
| --- | --- | --- | --- | --- |
| azul | `#C6D8EC` | `#88B6E4` | `#1E4B7A` | vidrio, plástico, líquidos, equipos |
| añil | `#D6DEF4` | `#7B93D6` | `#3E61AD` | proteínas, receptores |
| turquesa | `#D4EFE6` | `#92CEB8` | `#3E8066` | bacterias, vectores, cultivos |
| verde | `#D8EDD4` | `#76B87A` | `#46824A` | plantas, medios, señal positiva |
| hueso | `#F6E6C8` | `#E8C99B` | `#A8743A` | hueso, tejido, madera, membranas lipídicas |
| naranja | `#FCE0C8` | `#F29B4B` | `#9C5016` | tapas, ligandos, energía |
| rosa | `#F8CED4` | `#F2B4BC` | `#BA6472` | tejidos blandos, órganos, sangre |
| violeta | `#E4DCF6` | `#B096E6` | `#6854A4` | células inmunes, núcleos, enzimas |
| neutro | `#F1F5F9` | `#CBD5E1` | `#64748B` | metal, soportes, ejes |

- Un icono usa **1 a 3 familias**, no más.
- Se permiten tonos intermedios dentro de un degradado, pero al menos el **80 %** de
  los usos de color deben quedar cerca de la paleta (ΔE ≤ 18).
- Mismo objeto, mismo color en toda la colección: tapas de Falcon 15 mL naranja,
  50 mL azul; núcleos violeta; hueso en familia hueso; sangre en rosa/rojo.

## 4. Volumen y luz

- Estilo **pastel 2.5D**: volumen suave con degradados, nada de sombras proyectadas.
- Prohibido: `<filter>`, `feDropShadow`, `feGaussianBlur`.
- Degradado lineal para cuerpos (luz arriba a la izquierda, sombra abajo a la derecha)
  o radial para esferas (`cx≈35% cy≈35%`).
- Un brillo blanco opcional (`#FFFFFF`, `opacity` 0.4–0.65, trazo redondeado).
- Un único punto de luz para todo el icono.

## 5. Perspectiva

- **Material y equipos**: vista frontal o 3/4 suave (tubos, matraces, equipos de mesa).
- **Células, moléculas, proteínas, órganos**: de frente, sin perspectiva isométrica.
- **Gráficos y símbolos**: totalmente planos, sin degradados.
- Gradillas, placas y cajas: isométrico con el mismo ángulo que las gradillas existentes.

## 6. Texto

- Sin texto dentro del icono: las etiquetas van en la figura, no en el icono.
- Excepciones: `Quimica/` (símbolos de átomos) y `Graficos_y_Simbolos/`.
- Si hay texto: `font-family="Inter, 'Segoe UI', Arial, sans-serif"`, y para el halo
  blanco se dibuja un `<text>` blanco con trazo **detrás** (no `paint-order`).

## 7. Estructura del archivo

- SVG limpio y editable: sin `<script>`, sin `<image>` raster, sin enlaces externos.
- Partes con nombre: `<g id="tapa">`, `<g id="liquido">`, `<g id="nucleo">`… para que
  se puedan recolorear y animar en SVGlab.
- Los `id` de degradados son **únicos en todo el repositorio**: prefijo con el nombre
  del icono, p. ej. `id="matrazaf_vidrio"`.
- Nombre de archivo: `Palabra_palabra.svg`, solo letras, números y `_`, en español y
  descriptivo (`Proteina_globular_dos_dominios.svg`, no `Protein2.svg`).

## 8. Antes de publicar (recomendado)

```bash
python3 scripts/check_style.py Carpeta/Icono_nuevo.svg   # cumple el estilo
python3 scripts/build_catalog.py                          # valida y regenera el catálogo
```

Y mirar el icono junto a 3–4 vecinos de su categoría en el catálogo: si salta a la
vista, no está terminado.
