# Manual de usuario de Sabueso

Manual de usuario

Autores: Cristian Huanca y Cristhian Sanchez · Profesor: Diego Aracena Pizarro · Asignatura: Proyecto IV · Universidad de Tarapacá · 30 de noviembre de 2026

# I. INTRODUCCIÓN

Sabueso ayuda a revisar el cultivo de tomate por hilera y zona. El operario lleva el robot Unitree Go2 por las hileras con el control remoto. Mientras avanza, el robot fotografía las plantas, cuenta los frutos verdes y maduros y guarda cada foto con su hilera y su zona. Después, el agricultor abre la web de Sabueso para ver qué zonas se observaron, cuántos frutos se contaron y cómo cambió cada zona entre un recorrido y otro.

Este manual es para dos personas: el operario, que hace el recorrido con el robot, y el agricultor o encargado, que consulta los resultados. No hace falta saber programar. El equipo técnico instala el software en el robot y lo pone en marcha; esos pasos están en el anexo A.

## 1.1. Qué hace Sabueso

- Cuenta los frutos verdes y maduros. Un fruto que aparece en varias fotos se cuenta una sola vez.
- Guarda las fotos y los conteos por hilera, zona, recorrido y día.
- Muestra una zona que no se recorrió como «Sin datos». Una zona sin información nunca aparece como sana.

## 1.2. Límites actuales

- El robot no se mueve solo. El operario lo guía con el control remoto durante todo el recorrido.
- Sabueso no diagnostica enfermedades. La detección de maleza y de signos en el follaje todavía no está disponible, aunque la web ya tiene los espacios para mostrarlas.
- Los conteos sirven para decidir dónde revisar y no reemplazan un conteo a mano. En las pruebas con imágenes de otro invernadero, el conteo de cada foto se alejó en torno a un 11 % del conteo real (mediana). En Pampa Concordia todavía no se ha medido.

# II. ANTES DE EMPEZAR

## 2.1. Equipos necesarios

###### Tabla 1. Equipos para un recorrido

| Equipo | Para qué sirve |
| --- | --- |
| Robot Unitree Go2 con la batería cargada | Recorrer las hileras y tomar las fotos |
| Control remoto del Go2 | Guiar al robot por la hilera |
| Router portátil «Sabueso-Campo», con batería | Une el robot y el notebook en una red local; no necesita Internet |
| Notebook, tablet o teléfono con navegador web | Abrir la web de Sabueso |

## 2.2. Seguridad

- No deje el robot sin supervisión mientras está encendido.
- Avance despacio, a paso lento (unos 0,3 m/s). A mayor velocidad el robot puede pasar frente a un fruto sin alcanzar a detectarlo.
- Mantenga a las personas y a los animales lejos del robot y deténgalo con el control remoto ante cualquier obstáculo.
- Siga las indicaciones del fabricante del Go2 sobre la batería, la carga y el uso en exteriores.

# III. CONECTARSE A SABUESO

1. Encienda el router «Sabueso-Campo» y espere a que su red Wi-Fi aparezca.
2. Encienda el Go2 siguiendo el manual del fabricante. Al arrancar, el robot se conecta solo a la red del router.
3. Pida al equipo técnico que inicie Sabueso en el robot (anexo A). Este paso se repite cada vez que se enciende el robot.
4. Conecte el notebook, la tablet o el teléfono a la red Wi-Fi «Sabueso-Campo».
5. Abra el navegador en la dirección `http://10.42.10.110:5000`. En el laboratorio, con el robot conectado por cable, la dirección es `http://192.168.123.18:5000`.

La web tiene una barra lateral con cuatro secciones: «Inicio», «Zonas», «Recorrido» e «Historial». En las secciones de consulta, el selector «Mostrar» permite elegir entre «Último día (todos sus recorridos)» y un recorrido en particular.

# IV. HACER UN RECORRIDO

Cada recorrido corresponde a una hilera y una zona. Para revisar varias zonas, haga un recorrido por cada una.

![Sección Recorrido con el video en vivo, la elección de hilera y zona y el botón para iniciar](figuras_informe_final/web_recorrido.png)

##### Figura 1. Sección «Recorrido» (sin robot conectado, el video muestra «Sin señal»)

1. Abra la sección «Recorrido».
2. Revise que el recuadro «En vivo» muestre la imagen de la cámara del robot. Si dice «Sin señal», consulte el capítulo VI.
3. Elija la «Hilera» y la «Zona» donde va a trabajar. Si deja la opción «Sin indicar», las fotos se guardan como «Sin zona» y no aparecen en el mapa.
4. Pulse «Iniciar recorrido». Desde ese momento, el robot analiza la cámara y guarda las capturas.
5. Lleve el robot por la zona con el control remoto, despacio y con la cámara frontal hacia las plantas.
6. Al terminar la zona, pulse «Detener recorrido». El recorrido queda como «Completado».
7. Para seguir con otra zona, elija la nueva hilera y zona y pulse otra vez «Iniciar recorrido».

El robot guarda una captura cada vez que aparece un fruto nuevo y, aunque no aparezca ninguno, una cada 10 segundos. Así, una zona recorrida sin frutos queda registrada como observada.

Solo puede haber un recorrido a la vez. Si el notebook pierde la conexión, el recorrido sigue en el robot; al volver la conexión, recargue la página. Si el recorrido termina sin que nadie lo detenga, por ejemplo por un error del programa, queda como «Incompleto» y la web muestra un aviso, porque sus zonas pueden haber quedado sin datos. El apartado «Salida del proceso» muestra los últimos mensajes del robot, que sirven al equipo técnico para encontrar la causa.

# V. CONSULTAR LOS RESULTADOS

## 5.1. Inicio

«Inicio» muestra el resumen del día: las capturas, las zonas observadas, las zonas por revisar y los frutos contados. Debajo aparecen el estado de las zonas, la lista de zonas por revisar, ordenada de la más urgente a la menos, y las últimas capturas.

![Resumen del día con capturas, zonas observadas, zonas por revisar y frutos contados](figuras_informe_final/web_inicio.png)

##### Figura 2. Sección «Inicio»

## 5.2. Zonas

«Zonas» muestra el mapa de hileras y zonas. Cada zona tiene un color según su estado (tabla 2). Al pulsar una zona se abre su ficha, con la última captura y un recuadro sobre cada fruto detectado, los frutos verdes y maduros contados, la maleza, los signos en el follaje, el número de capturas y el modelo que las analizó. La ficha también muestra el historial de la zona en los recorridos anteriores y sus capturas.

![Mapa de tres hileras y doce zonas con la ficha de la zona seleccionada](figuras_informe_final/web_zonas_5.png)

##### Figura 3. Sección «Zonas» con la ficha de una zona

###### Tabla 2. Estados de una zona

| Estado | Qué significa | Qué hacer |
| --- | --- | --- |
| Sin alertas registradas | La zona se recorrió y no tiene alertas | Revisar los conteos de frutos si interesa |
| Revisar maleza | Se detectó maleza | Revisar la zona en terreno |
| Revisar follaje | Se detectaron signos en el follaje | Revisar la zona en terreno |
| Análisis pendiente | Hay capturas que todavía no se analizan | Esperar y recargar la página |
| Sin datos | La zona no se recorrió en el periodo elegido | Incluirla en el próximo recorrido |

Mientras no estén disponibles los detectores de maleza y follaje, ninguna zona pasará a «Revisar maleza» ni a «Revisar follaje». Hasta entonces, use los conteos de frutos y las fotos de cada zona para decidir dónde ir.

## 5.3. Historial

«Historial» muestra un gráfico con las zonas por revisar en cada recorrido, una tabla por día y la lista de recorridos, del más reciente al más antiguo. Cada recorrido indica su estado: «En curso», «Completado», «Incompleto» o «Cancelado». Al elegir un recorrido se ven solo sus datos.

![Historial con el gráfico de zonas por revisar y la tabla por día](figuras_informe_final/web_historial.png)

##### Figura 4. Sección «Historial»

# VI. PROBLEMAS FRECUENTES

###### Tabla 3. Problemas frecuentes y cómo resolverlos

| Problema | Causa probable | Qué hacer |
| --- | --- | --- |
| La web no abre | El equipo no está en la red «Sabueso-Campo» o Sabueso no se ha iniciado en el robot | Conectarse a «Sabueso-Campo»; si sigue igual, pedir al equipo técnico que inicie Sabueso |
| «En vivo» dice «Sin señal» | La transmisión de la cámara no está iniciada | Pedir al equipo técnico que inicie Sabueso; si la señal se corta durante el recorrido, el robot reconecta la cámara solo |
| Aviso «El dock no tiene modelo: no se detecta nada.» | Falta el modelo de detección en el robot | Avisar al equipo técnico para que copie el modelo |
| «No se pudo consultar el estado del recorrido» | Se perdió la conexión con el robot | Revisar el Wi-Fi y pulsar «Reintentar» |
| No se puede iniciar un recorrido | Ya hay otro recorrido en curso | Detener el recorrido actual |
| Una zona recorrida aparece «Sin datos» | El recorrido se inició con otra zona o con «Sin indicar» | Revisar la hilera y la zona antes de iniciar y repetir el recorrido |
| Un recorrido quedó «Incompleto» | El programa del robot se detuvo solo | Repetir la zona y avisar al equipo técnico con lo que muestra «Salida del proceso» |
| «Imagen no disponible» | La foto no se pudo cargar | Recargar la página; si sigue, avisar al equipo técnico |

# ANEXO A. PARA EL EQUIPO TÉCNICO

Los comandos se ejecutan desde la raíz del repositorio en un PC con Linux, WSL o la máquina virtual de la guía, conectado a la misma red que el robot. Cada script pide la contraseña del robot por SSH. En el laboratorio, con cable, la dirección del robot es `unitree@192.168.123.18`.

```bash
bash scripts/preparar_dock.sh unitree@10.42.10.110                  # una vez por robot
bash scripts/subir_al_robot.sh unitree@10.42.10.110                 # en cada versión nueva
bash scripts/iniciar_en_robot.sh unitree@10.42.10.110 iniciar cpu   # cada vez que se enciende el robot
bash scripts/iniciar_en_robot.sh unitree@10.42.10.110 estado        # revisar que la web y la cámara estén activas
bash scripts/iniciar_en_robot.sh unitree@10.42.10.110 detener       # apagar los servicios
```

La configuración del router «Sabueso-Campo» y la conexión Wi-Fi del robot están en `documentacion/guias/operacion_campo.md` y `documentacion/guias/wifi_dock.md`.
