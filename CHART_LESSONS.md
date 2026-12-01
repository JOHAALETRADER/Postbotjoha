# Lecciones de gráficos

Aprobado por Johanna el 1 de diciembre de 2026. Martes 16:00 indicadores
(fondo negro y MACD completo); jueves 16:00 patrón de vela (fondo blanco).
America/Bogota. Destinos fijos: -1001822808132 y -1001946870620, tema 8.

Las imágenes se calculan con datos sintéticos, Pillow y la firma PNG original.
No requieren generación de imágenes ni crédito OpenAI. Catálogo inicial:
4 ejemplos EMA/MACD (continuidad y fallo, alcista y bajista) y 8 patrones.
Cada catálogo rota por semana; se puede ampliar sin cambiar los horarios.

Control privado del administrador: /lecciones, /lecciones pausar,
/lecciones reanudar. CHART_LESSONS_ENABLED=false desactiva la serie.
Independiente de los artículos y saludos existentes. Registro separado en
EDU_DATA_DIR/chart_lessons.sqlite3. Claim por fecha y destino antes de enviar;
un estado sending/uncertain nunca se reintenta automáticamente. Revisar el
destino antes de cualquier recuperación manual.

Ventana 16:00–16:14; un proceso que arranca después de las 16:00 no recupera
el envío de ese día. Nunca se publica una prueba en el arranque. Se verifican
identidades y permisos por getChat/getChatMember. El ID de tema 8 procede del
enlace autorizado; Telegram Bot API no permite consultar arbitrariamente el
nombre del tema por ID. El primer envío verifica el message_thread_id devuelto;
los fallos no provocan envío al tema general.

Se suspende la fecha si un borrador manual del mismo bot está programado a
menos de dos horas del horario de lección. No se pueden detectar publicaciones
manuales futuras ajenas al bot ni futuras modificaciones de otros servicios.
Los horarios fijos conocidos 11:00 y 19:00 dejan separación suficiente.

Pruebas: python -W error -m unittest discover -s . -p test_chart_lessons.py -q
Baseline previo: 861b7beda0ed493488f5d1e1f1ddb00aaa162250.
