# Brief del póster de la feria: Sabueso

Usa la skill **$posterly** (instalada en `C:\Users\alumnos.LAPTOP-LGABPBVS\.codex\skills\posterly\SKILL.md`) y sigue su flujo completo para un póster nuevo. Trabaja de forma no interactiva: las decisiones que la skill pediría al usuario ya están respondidas abajo; aplica su excepción no interactiva para la dirección de diseño (renderiza 2 o 3 candidatos, elige uno, registra el motivo y bloquéalo).

## Entorno

- Intérprete dedicado de posterly (Playwright, Chromium y PyMuPDF ya instalados): `C:\Users\alumnos.LAPTOP-LGABPBVS\.venvs\posterly\Scripts\python.exe`. Úsalo para todas las herramientas de la skill. No instales nada en otro entorno.
- Carpeta de trabajo y de salida: `documentacion/fases/poster/` (relativa a la raíz del repositorio). No modifiques archivos fuera de esa carpeta.
- No hagas commits.

## Respuestas a la etapa de descubrimiento

| Decisión | Respuesta |
| --- | --- |
| Evento | Feria de proyectos de Proyecto IV, Departamento de Ingeniería en Computación e Informática, Universidad de Tarapacá (Arica). No hay especificación oficial publicada: no busques una. |
| Lienzo | A1 vertical, 594 × 841 mm. |
| Idioma | Español de Chile, con tildes correctas. Sin anglicismos innecesarios. |
| Paleta | Verde de la plataforma web de Sabueso como color principal (`#2e7d4f`, oscuro `#1f5c39`, suave `#dcefe2`) y rojo tomate como acento solo para «maduro» y cifras clave (por ejemplo `#c0392b`). Neutros: tinta `#1b2420`, texto secundario `#55605b`, fondo `#f4f6f5`. Activa la regla de dos familias de color (regla 4). Sin degradados. |
| Logos | `assets/logo_uta.png` (escudo de la Universidad de Tarapacá) a la izquierda del encabezado y `assets/logo_dici.png` (Departamento) a la derecha. |
| QR | `assets/qr_repositorio.png` apunta a https://github.com/Cristhian-S1/farmbot. Etiqueta: «Código, informe y pruebas». |
| Densidad | 5 o 6 bloques. Póster para leer de pie a 1,5 m: pocas palabras, cifras grandes. Cuerpo de texto ≥ 24 pt equivalente en A1; títulos de bloque ≥ 40 pt. |
| Identidad | No anónimo. Autores: Cristian Huanca y Cristhian Sanchez. Profesor: Diego Aracena Pizarro. Asignatura: Proyecto IV, 2026. Cliente: productores de tomate de Pampa Concordia, Arica. |

## Fuente de verdad

`documentacion/fases/informe_final_sabueso.md`. **No inventes cifras.** Cada número del póster debe aparecer en ese informe con la misma condición. Si una cifra necesita contexto para no engañar, el contexto va en el póster, en letra menor pero legible.

## Contenido

**Título:** Sabueso: monitoreo terrestre del cultivo de tomate con el robot Unitree Go2
**Bajada:** El robot recorre las hileras, cuenta los frutos verdes y maduros, y muestra al agricultor un mapa de zonas por revisar.

Bloques sugeridos (puedes reordenar o fusionar):

1. **Problema.** En Pampa Concordia el cultivo se revisa a pie, con anotaciones que no se pueden comparar entre visitas. Los problemas se detectan tarde y no queda historial por hilera y zona.
2. **Cómo funciona.** Cámara del Go2 → detector de frutos en el dock Jetson (Faster R-CNN, ONNX) → seguimiento: cada fruto recibe un número y se cuenta una vez → API con SQLite → web con mapa, ficha e historial por zona. Figura: `assets/arquitectura_final.png` (o un diagrama simplificado propio de 4 o 5 pasos si se lee mejor a distancia).
3. **Detección y seguimiento.** Figura: `assets/deteccion_ejemplo.jpg` (cajas verdes = fruto verde, rojas = maduro, con su número de seguimiento). Pie obligatorio: «Detecciones reales del modelo de Sabueso sobre una imagen de AerialYield-T2M (Azam, 2026, CC BY 4.0).»
4. **Resultados** (cifras grandes, cada una con su condición):
   - mAP@0,5 = **0,731** en el conjunto de prueba de AerialYield-T2M (95 imágenes de otro invernadero).
   - **0,46 s** por cuadro de cámara en el dock del robot (CPU).
   - Ficha de zona en **14,9 ms** (p95) con 200 zonas; el requisito pide menos de 2 s.
   - **48 de 48** capturas registradas sin pérdidas ni duplicados, con la API caída al inicio de la prueba.
   - **54** pruebas automatizadas que pasan.
   - Conteo frente a anotaciones: −4,5 % en total, pero 11,4 % de error mediano por imagen.
5. **Plataforma web.** Figura: `assets/web_zonas_5.png` (mapa de hileras y ficha de zona). Opcional: `assets/web_inicio.png`.
6. **Qué falta.** Navegación autónoma con módulo de seguridad; detección de maleza y de daño en hojas; medir el conteo con imágenes del propio Go2 en el invernadero. Hoy el operario guía al robot con el control remoto.

Pie: créditos (autores, profesor, universidad, año), QR y la frase «Las cifras provienen del informe final de la Parte 3».

## Entregables

- `documentacion/fases/poster/poster.html` (fuente única; las imágenes por ruta relativa a `assets/`)
- `documentacion/fases/poster/poster.pdf` (una página, 594 × 841 mm, verificado con `verify-final`)
- `documentacion/fases/poster/poster.png` (vista previa)
- `design_tokens.json` y el registro de la decisión de diseño que exige la skill
- Al terminar, escribe en `documentacion/fases/poster/INFORME_POSTER.md`: dirección de diseño elegida y por qué, resultado de cada compuerta (gate) de la skill, advertencias aceptadas y cualquier punto que el equipo deba revisar.
