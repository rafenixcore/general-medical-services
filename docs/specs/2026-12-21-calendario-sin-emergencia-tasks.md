# Tasks — Calendarios de Pista y Disponible

> Plan por tareas con casillas (`- [ ]`) y registro de avance. La implementación local
> comenzó tras el «listo» del usuario. El usuario autorizó crear y verificar una copia
> de Neon. Después autorizó la migración, clasificación, despliegue y activación del modo
> de dos áreas desde enero de 2027, conservando los turnos anteriores como historial.

**Spec:** [2026-12-21-calendario-sin-emergencia.md](2026-12-21-calendario-sin-emergencia.md)

**Goal:** conservar a los nueve médicos de Emergencia como padrón informativo y operar
calendarios nuevos únicamente con Pista y Disponible, sin habilitaciones automáticas.

**Architecture:** política de áreas en el servidor, guardada por versión de calendario; clasificación
explícita del padrón; frontend y reportes derivados de la política del calendario.

**Tech Stack:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, React, TypeScript, pytest,
vitest.

**Estado:** fases 1 y 2 implementadas; tarea 3.1 verificada localmente. Copia de Neon
creada y restaurada en rama de verificación. Migración de esquema `20261221_0046`
aplicada a `main` y los nueve médicos clasificados como padrón informativo con auditoría.
El código se desplegó en Railway y Vercel mediante `d5bd7d8`. El usuario decidió
conservar todos los turnos existentes. Activación pendiente;
enero aún contiene ocho turnos de Emergencia. Pista y Disponible siguen sin asignación
automática.

**Asignación de modelos:** Luna realiza inspección y cambios delimitados. Sol entra solo
en reglas de servidor, persistencia e historial donde un error podría asignar médicos o
alterar reportes. El usuario realiza las decisiones y cambios manuales indicados abajo.

---

## Fase 0 — Conciliación y punto de partida

### Task 0.1 — Comparar los nueve con los registros actuales · Luna

**Tipo:** solo lectura. **Dependencia:** acceso verificable al directorio actual, sin
tomar pruebas, seeds ni respuestas antiguas como estado de producción.

- [x] Obtener de Neon los registros candidatos con identificador, nombre y rango.
- [x] Comparar los nueve nombres de la spec; separar coincidencias exactas, dudosas y ausentes.
- [x] Informar al usuario de las diferencias de nombre y recibir su confirmación de que
      los nueve candidatos corresponden. No crear ni editar registros.
- [x] Registrar el resultado y la fecha en esta tarea sin copiar datos sensibles que no
      hagan falta.

**Puerta de usuario 0A:** resuelta. El usuario confirmó los nueve registros candidatos y no
hay nombres ausentes que crear.

### Task 0.2 — Inventariar calendarios futuros · Luna

**Tipo:** solo lectura.

- [x] Identificar calendarios futuros, su estado, versiones y turnos de Emergencia
      existentes.
- [x] Presentar el inventario al usuario y pedir el mes efectivo del modo nuevo.

**Puerta de usuario 0B:** resuelta. El modo inicia en enero de 2027. El calendario de enero
está en borrador y ahora tiene 22 asignaciones, incluidas ocho de Emergencia. Su adaptación
requiere resolver el tratamiento de esos turnos sin borrarlos ni reasignarlos.

**Límite del período según el código actual:** las semanas son lunes-domingo y pertenecen
al mes en que cae su lunes. Por eso el calendario de enero de 2027 empieza el 4 de enero;
los días 1–3 quedan en la semana del calendario de diciembre de 2026.

### Task 0.3 — Resguardar el punto de partida · Sol solo si hay transición de datos

- [x] Preparar una copia de la base antes de cualquier cambio de datos reales y comprobar
      que se puede restaurar conforme al procedimiento del proveedor utilizado.
- [x] Documentar estado de la rama `development`, cambios locales ajenos y estado de las
      migraciones antes de empezar. No mezclar trabajo no relacionado.

---

## Fase 1 — Política y bloqueo en servidor · Sol

### Task 1.1 — Contrato y persistencia

**Archivos probables:** `backend/app/infrastructure/db/models/calendars.py`,
`backend/app/infrastructure/db/models/doctors.py`, migración Alembic, schemas y rutas.

- [x] Definir cómo se guarda el modo de áreas por calendario y la clasificación del padrón
      una vez conciliados los registros. Mantener el modo actual como valor inicial hasta
      la activación autorizada.
- [x] Dejar trazabilidad de autor y fecha de clasificación y cambios de modo.
- [x] Definir el contrato API para leer el modo y el padrón antes de añadir endpoints.
- [x] Probar que un calendario histórico conserva su modo al cambiar el interruptor.

### Task 1.2 — Una sola regla de elegibilidad

**Archivos probables:** `backend/app/application/calendars/assignment_service.py`,
`generation_service.py`, `service.py`, rutas de calendarios y motor de reglas.

- [x] Impedir que el padrón entre en candidatos, evaluación, asignación, reemplazo o
      generación, incluso con advertencias forzadas.
- [x] Exigir únicamente Pista y Disponible para cobertura y aprobación de un calendario
      nuevo de dos áreas; conservar las áreas de calendarios antiguos.
- [x] Evitar que una petición API cree un turno de Emergencia en modo de dos áreas.
- [x] Escribir pruebas de aceptación de API y servicio antes de la implementación.

### Task 1.3 — Reportes y consultas de servidor

**Archivos probables:** `backend/app/application/reports/report_service.py`, rutas de
reportes, generadores PDF/Excel y consultas operativas de Telegram.

- [x] Hacer que mensual, semanal, Excel, cobertura y carga de trabajo usen las áreas del
      calendario/período correspondiente, con totales y huecos coherentes.
- [x] Conservar los reportes históricos de tres áreas.
- [x] Revisar filtros por área y consultas del bot para no prometer Emergencia en el
      calendario vigente de dos áreas.
- [x] Añadir pruebas específicas de reportes actuales e históricos.

---

## Fase 2 — Pantallas y exportaciones visibles · Luna

**Dependencia:** contrato API de la fase 1 acordado. Luna no decide reglas de servidor.

### Task 2.1 — Sección informativa de médicos

**Archivos probables:** `frontend/src/features/doctors/DoctorsPage.tsx`, componentes de
Médicos y `frontend/src/api/doctors.ts`.

- [x] Mostrar los nueve del padrón confirmado en una subsección rotulada «Emergencia —
      informativo»; avisar si faltan registros según la conciliación.
- [x] Mostrar Pista y Disponible como únicas casillas operativas para los demás.
- [x] Conservar solo las marcas ya elegidas por el encargado; aceptar cero áreas
      operativas sin marcar otra por defecto.
- [x] Añadir pruebas de interfaz para cero, una y dos áreas.

### Task 2.2 — Calendario y reportes del panel

**Archivos probables:** `frontend/src/features/calendars/CalendarGrid.tsx`, modal de
asignación, pantallas de reportes y sus clientes API.

- [x] Construir la rejilla desde las áreas del calendario y mostrar solo Pista y
      Disponible en un calendario nuevo de dos áreas.
- [x] No mostrar el padrón en la selección, ni siquiera bajo «otros» o búsqueda.
- [x] Adaptar opciones y columnas de reportes; mostrar Emergencia cuando se consulta un
      calendario histórico de tres áreas.
- [x] Añadir pruebas visuales/de componentes de ambos modos.

---

## Fase 3 — Integración y entrega controlada

### Task 3.1 — Verificación integrada · Luna; Sol solo ante fallo de regla

- [x] Verificar los criterios implementados AC2–AC6 en pruebas locales y base de prueba.
- [x] Comprobar API, rejilla, aprobación semanal/mensual, PDF mensual, lista semanal,
      Excel y reportes de cobertura/carga en ambos modos.
- [x] Revisar que no cambien misiones, historial de médicos ni confirmaciones de turnos
      antiguos sin un requisito explícito.
- [x] Registrar resultados y límites en este archivo.

**Resultado local:** 420 pruebas backend pasaron en calendarios, médicos, reportes, bot y
migraciones; 57 pruebas frontend pasaron en calendario, lista de médicos y reportes. La
migración también se aplicó hasta `20261221_0046` en una base local aislada y se eliminó.
No se probó escritura de datos ni despliegue en Neon. AC1 y la lectura de estado real de
AC7 pertenecen al paso de transición: la clase de los nueve aún no está aplicada en
Neon; el calendario real de enero sigue sin cambiar.

### Task 3.2 — Cambios manuales del usuario

- [x] El usuario confirma que los nueve registros conciliados corresponden a la lista.
- [x] El usuario fija enero de 2027 como el primer período; el calendario de enero está
      en borrador y ahora tiene 22 asignaciones.
- [ ] El encargado elige y guarda manualmente Pista y/o Disponible para los demás
      médicos. Ningún agente rellena esas casillas por inferencia.
- [x] Tras revisar la copia, el usuario autorizó la migración de esquema y la
      clasificación de los nueve en producción.
- [x] El usuario decidió conservar todos los turnos existentes y clasificar a los nueve.
      Permanecen tres asignaciones de ellos en los días 1–3 de enero dentro del calendario
      de diciembre, y ocho turnos de Emergencia en el borrador de enero.
- [x] Conservar los ocho turnos de Emergencia y los otros catorce de enero en la
      versión 1 archivada, sin borrarlos ni convertirlos.
- [x] El usuario autorizó desplegar el código y reiteró enero de 2027 como inicio.
- [x] Activar dos áreas en la versión 2 vacía de enero y como valor de los calendarios
      nuevos a partir de ese período.

**Turnos de Emergencia conservados en la versión histórica de enero:**

| Fecha | Médico registrado |
|---|---|
| 2027-01-08 | Seiry M. Matos Ramirez |
| 2027-01-09 | Ericson Nuñez |
| 2027-01-13 | Elsa Morillo Ferreras |
| 2027-01-14 | Juan Garcia |
| 2027-01-23 | Rosa A. Perez |
| 2027-01-27 | Elsa Morillo Ferreras |
| 2027-01-29 | Vanessa Santana Brito |
| 2027-01-30 | Tony Rafael Luna Martinez |

### Task 3.3 — Verificación posterior · Luna; Sol si hay incidencia de datos

- [x] Confirmar con lecturas que el modo activo y el padrón son los aprobados.
- [x] Probar localmente la generación de datos para el PDF mensual actual e histórico,
      y la selección de versiones en la rejilla. La exportación autenticada en producción
      queda para la comprobación visual del encargado.
- [x] Registrar fecha, resultado y límites en este archivo.

---

## Orden de ejecución

| Orden | Tareas | Responsable | Espera al usuario |
|---|---|---|---|
| 1 | 0.1–0.2 | Luna | Coincidencias, ausencias, mes y turnos futuros |
| 2 | 0.3 | Sol, si habrá cambios de datos | Alcance de la transición |
| 3 | 1.1–1.3 | Sol | Autorización para implementar |
| 4 | 2.1–2.2 | Luna | Contrato de fase 1 |
| 5 | 3.1 | Luna; Sol si falla una regla | — |
| 6 | 3.2 | Usuario | Revisión y autorización de producción |
| 7 | 3.3 | Luna; Sol si hay incidencia | Activación realizada |

## Registro de avance

| Fecha | Task | Nota |
|---|---|---|
| 2026-12-21 | — | Spec y tareas documentadas a pedido del usuario. No se ha conciliado la base actual ni se ha implementado código. |
| 2026-12-21 | 0.1 | Neon, proyecto `turnos-medicos`, rama `main`, base `medical_shifts`; consultas SQL de solo lectura. Nueve candidatos activos encontrados. Coincidencias textuales exactas: Andry Pineda Mora y Maciel Reinoso Lorenzo; siete muestran diferencias de iniciales o grafía, informadas al usuario. El usuario confirmó que los nueve corresponden a la lista de la fotografía. En doctor_allowed_areas: siete tienen Pista, Disponible y Emergencia; Kaninsa tiene Disponible y Emergencia, sin Pista; Rosanny tiene solo Disponible. Ningún dato ni área se modificó. |
| 2026-12-21 | 0.1 | El usuario confirmó que los nueve registros coinciden con los nombres de la fotografía; se cierra la conciliación sin editar médicos. |
| 2026-12-21 | 0.2 | Calendarios futuros hallados: diciembre 2026 (parcial, versión 1 borrador, semanas 2026-12-07 a 2027-01-03) y enero 2027 (borrador, versión 1, semanas 2027-01-04 a 2027-01-31). Ambos tienen cero asignaciones, incluidas cero de Emergencia. El usuario fijó enero de 2027 como primer período; el borrador de enero queda dentro del alcance de implementación. |
| 2026-12-21 | 0.3 | Rama `development` con numerosos cambios locales previos ajenos a esta spec, incluidos archivos de Telegram y frontend. Se conservaron. Neon tenía revisión Alembic `20261116_0045`; se preparó `20261221_0046` sin aplicarla allí. Copia de producción pendiente antes de activación. |
| 2026-12-21 | 1.1–1.3 | Implementación local: política `three_areas`/`pista_disponible` por calendario y valor para nuevos calendarios; categoría `calendar`/`emergency_informational` por médico; API GET/PUT `/calendars/area-policy`, PUT `/doctors/{id}/scheduling-category`; bloqueos de candidatos y asignación, cobertura/aprobación, generación, PDF/Excel/reportes y resumen/recomendación del bot. Ninguno de los nueve fue clasificado en Neon ni se encendió el interruptor. |
| 2026-12-21 | 1.1–1.3 | Verificación: 390/394 pruebas integradas de calendarios, médicos y reportes pasaron; cuatro fallos de serialización de modelos sin guardar se corrigieron y 17/17 pruebas de rutas de médicos pasaron después. 40/40 pruebas de reportes pasaron tras el ajuste de Excel. La migración Alembic llegó a `20261221_0046` en una base aislada de prueba, que luego se eliminó. Pruebas focalizadas del bot: 4/4. |
| 2026-12-21 | 2.1–2.2 | Luna implementó sección informativa por categoría, casillas Pista/Disponible, rejilla por política, reportes por período y control visible del interruptor. Una revisión detectó que la lista/perfil de médicos aún mostraban la antigua marca de Emergencia; se corrigió sin alterar los datos almacenados. 43 pruebas frontend focalizadas y build pasaron; la corrección final de lista pasó 14 pruebas y build. |
| 2026-12-21 | 1.1–1.3 | Verificación adicional: un calendario borrador con huecos guardados no puede cambiar de política. PDF/Excel mensual, lista semanal, cobertura y carga respetan las áreas; resumen y recomendación del bot bloquean Emergencia en modo de dos áreas. 12 pruebas focalizadas finales pasaron. |
| 2026-12-21 | 1.1 | El límite confirmado de enero de 2027 se codificó en servidor: calendarios creados para períodos anteriores conservan tres áreas y un borrador previo no acepta el modo de dos áreas. 7/7 pruebas de política pasaron. |
| 2026-12-21 | 3.1 | Suite integrada repetida: 420/420 backend y 57/57 frontend pasaron; `git diff --check` limpio. Se confirma que el padrón informativo no modifica historial del médico, misiones ni confirmaciones; quedan sin verificar con estado real hasta la transición autorizada. |
| 2026-12-21 | 0.3 | Con autorización del usuario, se creó en Neon la instantánea manual `respaldo-antes-calendario-sin-emergencia-2026-12-21` (`snap-morning-resonance-aesz3cgn`) desde `main` (`br-plain-wildflower-ae4jhg6g`), proyecto `dawn-wind-18209788`, base `medical_shifts`, punto `2026-12-21T17:20:28Z` (LSN `0/6ACF58C8`), sin vencimiento configurado. Se restauró sin finalizar ni sustituir `main` en la rama `verificacion-respaldo-calendario-2026-12-21` (`br-young-frost-aeksmyvi`), que quedó `ready` y con `restored_from` igual a la instantánea. Consultas de solo lectura en ambas ramas coincidieron: Alembic `20261116_0045`, 76 médicos, 4 calendarios, 301 asignaciones y 149 reglas de áreas. No se aplicó migración, clasificación, cambio de modo ni despliegue. La rama de verificación y la instantánea se conservan para la transición; no finalizar la restauración sobre `main` sin nueva autorización. |
| 2026-12-21 | 3.2 | Antes de la transición se releyó Neon: el borrador de enero de 2027 ya tenía 22 asignaciones, ocho de Emergencia; el calendario de diciembre contenía tres asignaciones de los nueve en 2027-01-01 (Kaninsa, Disponible), 2027-01-02 (Erika, Pista) y 2027-01-03 (Paola, Emergencia). Se pidió decisión al usuario; ninguna asignación fue borrada, convertida ni reasignada. |
| 2026-12-21 | 0.3/3.2 | Se creó una copia adicional del estado previo a la migración, rama Neon `respaldo-pre-migracion-2026-12-21-1728` (`br-still-lake-aehytaqw`), hija de `main`, sin compute ni vencimiento. La migración SQL equivalente al archivo Alembic `20261221_0046` se probó en rama temporal: 76 médicos con categoría `calendar`, 4 calendarios con `three_areas`, 301 asignaciones, dos restricciones CHECK y revisión `20261221_0046`. Se aplicó a `main` y se eliminó la rama temporal. Lectura posterior en `main`: revisión `20261221_0046`, 301 asignaciones, cero médicos clasificados y cero calendarios de dos áreas. Sin activación ni despliegue. |
| 2026-12-21 | 3.2 | El usuario eligió conservar los turnos existentes y clasificar a los nueve registros conciliados. Se cambió únicamente `doctors.scheduling_category` de esos nueve a `emergency_informational`, con `scheduling_category_changed_by='codex'`, fecha de cambio y nueve eventos `doctor_updated` de auditoría que registran la autorización y la conservación de asignaciones. Verificación en Neon `main`: nueve informativos, 67 de calendario, 149 reglas de áreas y 301 asignaciones. Siguen las tres asignaciones de los nueve en 1–3 de enero (calendario de diciembre), los ocho turnos de Emergencia del borrador de enero y cero calendarios en modo de dos áreas. Sin cambios en `doctor_allowed_areas`, activación ni despliegue. |
| 2026-12-21 | 3.2–3.3 | El usuario autorizó archivar el borrador de enero y abrir una versión operativa vacía. Respaldo Neon `br-summer-glitter-ae3gopqx` creado antes del cambio. Migración `20261221_0047` y transición condicional probadas en `br-empty-paper-aerof5i0` y aplicadas en `main`. Resultado: versión 1 `bc18d077-332f-4921-a038-b618a9a63be9` archivada con 22 turnos (8 de Emergencia) y 4 semanas; versión 2 `cb99f037-6579-44db-8de4-28addc404261` en borrador, 0 turnos y 4 semanas. Interruptor `pista_disponible`, 301 asignaciones totales, 9 médicos informativos y 67 de calendario; los 3 turnos limítrofes de diciembre persisten. Auditoría de transición registrada. Commit `8be1fc3` en `master`, Railway `SUCCESS`, Vercel `READY`, `/api/health/ready` confirmó conexión a Neon. Pasaron 240 pruebas backend relevantes, 32 pruebas de rejilla y build. No se ejecutó exportación autenticada en producción; la separación de datos para PDF mensual y rejilla se probó localmente. |
| 2026-12-21 | Despliegue | Se preparó una copia aislada de `master` para excluir cambios locales ajenos (permisos y Telegram). 29 pruebas backend, 18 frontend y build de producción pasaron. Commit `d5bd7d8` en `master`; Vercel Preview y Production `READY`, Railway Production `SUCCESS`. La API `/api/health/ready` respondió `{"status":"ok","database":"connected"}` y las rutas nuevas responden 401/405 sin credenciales. Lectura posterior de Neon: revisión `20261221_0046`, nueve médicos informativos y 67 de calendario; diciembre conserva 83 asignaciones y enero 22 (ocho de Emergencia). Ambos calendarios siguen en `three_areas`. No se activó el interruptor ni se editaron turnos o casillas. |
