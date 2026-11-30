# Informe del póster de la feria

Póster de Sabueso para la feria de Proyecto IV (punto 4 de la rúbrica de la Parte 3). Se hizo con la skill [posterly](https://github.com/Chenruishuo/posterly) siguiendo `BRIEF.md`. Codex (gpt-6-luna) compuso los candidatos, eligió la dirección de diseño y armó el HTML. Codex se detuvo antes de las compuertas de medición; Claude terminó el ciclo de compuertas, corrigió los defectos visuales y verificó el PDF.

## Archivos

| Archivo | Contenido |
| --- | --- |
| `poster.pdf` | Póster final para imprimir: una página A1 vertical (594 × 841 mm), fuentes incrustadas |
| `poster.png` | Vista previa |
| `poster.html` | Fuente única; las imágenes se cargan desde `assets/` |
| `assets/` | Logos institucionales, QR al repositorio, imagen de detección y capturas de la web |
| `candidatos/` | Los tres candidatos de diseño que renderizó Codex |
| `design_tokens.json`, `GATE_REPORT.json`, `gates_final.txt`, `style_check.json` | Decisión de diseño y resultados de las compuertas |

Para volver a generar el PDF:

```bash
PY=~/.venvs/posterly/Scripts/python.exe; SK=~/.codex/skills/posterly
$PY $SK/tools/run_gates.py poster.html --tokens design_tokens.json --style-disable=
$PY $SK/tools/render_preview.py poster.html --pdf poster.pdf --png poster.png
```

## Dirección de diseño

Dos columnas en A1 vertical, con el verde de la plataforma web de Sabueso como color principal y el rojo tomate solo para las cifras clave y lo maduro. Las reglas de dos familias de color y sin degradados están activadas. El encabezado lleva el escudo de la Universidad de Tarapacá y el logo del Departamento; el QR al repositorio va en el bloque final. Los seis bloques siguen el orden problema, flujo, detección, resultados, plataforma web y pendientes.

## Correcciones sobre la versión de Codex

| Defecto | Corrección |
| --- | --- |
| El título era verde sobre el fondo verde del encabezado (contraste 1:1) | Título en blanco |
| «Sabueso reúne» en rojo sobre verde (contraste 1,08:1) | Usa la tinta del callout |
| Columnas desbalanceadas, con 430 px de diferencia y unos 590 px vacíos | QR al bloque 6, captura de la web a ancho completo, una frase sobre el seguimiento e imagen de detección más grande |
| Pasos del flujo partidos en líneas de una palabra | Textos más cortos |
| Fuentes Charter e Inter no instaladas | Respaldo con Georgia y Arial, que están en la lista blanca de posterly e instaladas en Windows |
| Marca de posterly pegada al título («Go2⊕») | Se quitó; la marca de la esquina, que es obligatoria, se mantiene |
| «Incidencia de limpieza de pruebas» | Se corrigió a defecto de la API, que no cierra sus conexiones SQLite, como indica el informe |
| Redacción con giros de texto automático (bajada larga, negritas decorativas en el recuadro, títulos de bloque largos) | Pasada con la skill humanizer: bajada en una línea, recuadro sin negrita y títulos «El problema», «Cómo funciona» y «Lo que falta» |
| «Las 54 pruebas pasan entre Linux y Windows» daba a entender que cada sistema pasa las 54 | «Repartidas entre Linux y Windows»: según el informe, 40 pasan en Linux y 37 en Windows, y juntas cubren las 54 |

## Resultado de las compuertas

| Compuerta | Resultado |
| --- | --- |
| preflight (obligatoria) | PASA |
| style (obligatoria, reglas 1 a 14 con 4 y 5 activadas) | PASA |
| asset (procedencia de figuras) | NO EJECUTADA: no se usó el manifiesto de procedencia; las figuras son propias del proyecto |
| measure (obligatoria) | PASA: diferencia entre columnas de 0,14 px; separación entre tarjetas de 37,8 px; 40,7 px hasta el pie |
| polish (sugerencias) | PASA con 10 sugerencias aceptadas (abajo) |
| Verificación final del PDF | Hecha con PyMuPDF porque `pdfinfo` no está instalado: 1 página, 594,1 × 841,0 mm, 7 fuentes TrueType incrustadas, 5 imágenes |

Sugerencias aceptadas:

- **Viudas (8):** últimas líneas cortas en algunos párrafos y viñetas. Se reescribieron varias frases; las que quedan no afectan la lectura y seguir reescribiendo movería la alineación.
- **QR al 14 % del ancho de la tarjeta:** es intencional. En A1 mide unos 4 cm, suficiente para escanearlo a la distancia de lectura.
- **Sin marca de posterly en el contenido:** se quitó a propósito (ver correcciones).

## Para revisar antes de imprimir

- Todas las cifras provienen de `documentacion/fases/informe_final_sabueso.md` y llevan su condición en el bloque 4.
- Si la feria pide otro tamaño, cambiar `@page` y las medidas de `.poster` en `poster.html` y volver a ejecutar las compuertas.
- Para un flyer en A4 o A5, conviene una versión aparte con menos texto; escalar este PDF deja el cuerpo de texto demasiado pequeño.
