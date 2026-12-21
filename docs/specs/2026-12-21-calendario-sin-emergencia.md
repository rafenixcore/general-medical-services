---
spec: calendario-sin-emergencia
version: 1.6.0
status: active
created: 2026-12-21
updated: 2026-12-21
---

# Spec — Calendarios de Pista y Disponible con padrón informativo de Emergencia

**Tareas de implementación:** [2026-12-21-calendario-sin-emergencia-tasks.md](2026-12-21-calendario-sin-emergencia-tasks.md)

## Objetivo

Permitir que los calendarios operativos nuevos trabajen solo con **Pista** y **Disponible**.
Los nueve médicos de Emergencia tienen días fijos fuera de esta planificación: deben figurar
en una sección informativa y nunca aparecer como candidatos ni ser asignados a estos
calendarios. La decisión de habilitar Pista o Disponible para cada uno de los demás médicos
corresponde al encargado.

## Fuente y límite de la información

Solicitud del usuario del 2026-12-21 y fotografía enviada ese día por correo. Los nombres
transcritos de la fotografía son la referencia para la conciliación, **no una afirmación de
que existan hoy en la base de datos**:

1. Andry Pineda Mora
2. Crismeldy María Cruz Custodio
3. María Cruz Bencosme
4. Kaninsa González Corporán
5. Rosanny Mercedes Suero de León
6. Frannia Isamar Gómez Feliz
7. Paola Bido Cruz
8. Maciel Reinoso Lorenzo
9. Erika Socías Acosta

El 2026-12-21 el usuario confirmó que los nueve candidatos consultados en Neon corresponden
a los nombres de la fotografía, incluidas las diferencias de iniciales y grafía observadas.
Los nueve registros existentes quedan conciliados para el plan; no se creó ningún registro.

## Estado actual verificado en el código

| Pieza | Hecho observado |
|---|---|
| Áreas | `emergencia`, `pista` y `disponible` están en el catálogo inicial (`backend/app/domain/catalogs.py`). |
| Médicos | `doctor_allowed_areas` registra las áreas permitidas por médico; no hay una clasificación explícita de padrón informativo (`backend/app/infrastructure/db/models/doctors.py`). |
| Asignación manual | El área no permitida es un bloqueo duro, pero aún no existe un bloqueo para el padrón informativo (`backend/app/application/calendars/assignment_service.py`). |
| Cobertura | Aprobar una semana o un mes exige cubrir cada área activa y requerida (`backend/app/application/calendars/service.py`). |
| Generación | La lista de áreas requeridas está fija en tres códigos (`backend/app/application/calendars/generation_service.py`). El modo solo manual ya está activado por defecto en configuración; el motor automático sigue existiendo. |
| Rejilla y PDF mensual | La rejilla recibe todas las áreas del catálogo y el PDF mensual las usa para columnas y porcentajes (`frontend/src/features/calendars/CalendarGrid.tsx`, `backend/app/application/reports/report_service.py`). |
| Reportes | Cobertura, carga de trabajo, Excel y lista semanal usan asignaciones y/o el catálogo; hay opciones visibles de Emergencia en la interfaz. |
| Interruptores | Existen otros feature flags, pero ninguno desactiva Emergencia en todo el flujo. |

 La revisión inicial del código corresponde al árbol de trabajo local, que contiene cambios ajenos
a esta spec. La base Neon `turnos-medicos` / `medical_shifts` se inspeccionó en solo lectura
el 2026-12-21. Se encontraron nueve candidatas activas y dos calendarios futuros en borrador;
no se modificaron datos. El detalle de conciliación está en el archivo de tareas.

## Decisiones confirmadas por el usuario

| # | Decisión |
|---|---|
| D1 | Los nueve nombres de la fotografía son exclusivos del servicio de Emergencia y quedan solo para consulta informativa en este sistema. |
| D2 | Los nueve no aparecen en calendarios nuevos, candidatos, asignación manual ni generación automática, porque ya tienen días fijos. |
| D3 | Para los demás médicos desaparece Emergencia como opción operativa; se ofrecen casillas de Pista y Disponible. |
| D4 | No se marca Pista ni Disponible automáticamente, incluso si un médico tenía Emergencia marcada. El encargado elige y guarda cada combinación. |
| D5 | No se crean médicos ausentes ni se resuelven coincidencias dudosas sin decisión del usuario. |
| D6 | El usuario autorizó implementar, desplegar y activar enero de 2027 conservando todos los turnos existentes en una versión histórica. |
| D7 | El usuario confirmó el 2026-12-21 que los nueve registros candidatos consultados en Neon son los médicos de la fotografía. |
| D8 | Enero de 2027 es el primer período de dos áreas. Los 22 turnos originales, incluidos ocho de Emergencia, quedan intactos en la versión 1 archivada; la versión 2 operativa inicia vacía. |

## Diseño propuesto para implementar

1. Una política central del servidor define las áreas operativas de cada calendario. El
   interruptor de Emergencia afecta a **calendarios nuevos**; cada calendario conserva las
   áreas con las que fue creado. Así los reportes históricos no cambian al mover el
   interruptor.
2. Una clasificación explícita distingue el padrón informativo de Emergencia de los
   médicos que participan en calendarios. Se asociarán solo registros conciliados y
   confirmados. El servidor excluye el padrón en todas las rutas de candidatos, evaluación,
   asignación, reemplazo y generación, incluso si una petición evita la interfaz.
3. Para los demás médicos, la configuración actual de Pista y Disponible se conserva tal
   cual. La antigua marca de Emergencia deja de presentarse como habilitación actual; **no
   se transforma en otra marca**. Un médico sin ninguna de las dos áreas queda sin
   candidaturas hasta que el encargado decida.
4. La pantalla de Médicos ofrece una subsección informativa para el padrón de Emergencia.
   El formulario de los demás muestra Pista y Disponible sin preselecciones nuevas.
5. Calendario, cobertura obligatoria, resumen, PDFs, Excel, reportes y consultas operativas
   toman las áreas del calendario consultado. Los registros históricos de Emergencia siguen
   disponibles como historial del período al que pertenecen.
6. Antes de activar el modo nuevo en producción se verifica una copia restaurable de la
   base y se revisan los calendarios futuros existentes. No se eliminan ni reasignan
   turnos automáticamente.

La forma exacta de guardar la clasificación y la política se cerrará tras verificar los
registros y calendarios reales. No se introduce una segunda base de médicos sin necesidad
demostrada.

## Requisitos

- **R1** — La conciliación presenta para los nueve: coincidencia confirmada, coincidencia
  dudosa o ausencia, con referencia al registro cuando exista.
- **R2** — El padrón de Emergencia se muestra en una subsección informativa y conserva el
  vínculo con su registro existente cuando lo tenga.
- **R3** — Ningún médico del padrón puede aparecer en candidatos ni recibir un turno en
  calendarios nuevos, por interfaz o API, con o sin forzar advertencias.
- **R4** — Los demás médicos solo pueden habilitarse para Pista y/o Disponible; el sistema
  no marca ninguna de las dos áreas por inferencia.
- **R5** — Si un médico tenía solo Emergencia, puede quedar sin áreas operativas hasta la
  decisión del encargado, sin que el formulario lo obligue a elegir una por defecto.
- **R6** — Con Emergencia apagada, una fecha nueva exige solo Pista y Disponible para
  cobertura, aprobación y reporte; no crea un hueco de Emergencia.
- **R7** — El calendario mensual, la lista semanal y sus exportaciones reflejan las áreas
  del calendario consultado.
- **R8** — Los calendarios y asignaciones históricos mantienen sus áreas y reportes; un
  cambio del interruptor no reescribe ni oculta silenciosamente su historial.
- **R9** — El interruptor no modifica ni borra turnos futuros existentes. Se identifican y
  se presentan al usuario antes de cualquier transición.
- **R10** — Las consultas operativas, los conteos y los filtros que prometen describir el
  calendario vigente usan la misma política de áreas que la API del calendario.
- **R11** — Las decisiones sobre quién pertenece al padrón, cambios del encargado,
  activación del modo y eventuales excepciones dejan trazabilidad de autor y fecha.

## Criterios de aceptación

**AC1 — Conciliación sin altas automáticas**

- Dada la lista de nueve y los registros actuales, cuando se concilian los nombres,
  entonces se informa quién coincide, quién falta y quién requiere revisión; no se crean
  registros por coincidencia textual.

**AC2 — Padrón solo informativo**

- Dado un médico confirmado del padrón, cuando se abre Médicos, entonces aparece en la
  subsección informativa; cuando se consulta cualquier lista de candidatos o se envía una
  asignación manual o forzada, entonces no puede entrar al calendario.

**AC3 — Selección manual de áreas**

- Dado un médico ajeno al padrón que antes tenía Emergencia, cuando se abre su formulario,
  entonces Emergencia no figura como área actual y Pista/Disponible conservan únicamente
  las marcas que el encargado ya había elegido; ninguna marca aparece por conversión.
- Dado un médico sin Pista ni Disponible, cuando se guarda sin áreas, entonces no se
  vuelve candidato hasta que el encargado elija al menos una.

**AC4 — Calendario de dos áreas**

- Dado un calendario creado con el interruptor apagado, cuando se abre o se aprueba una
  semana o mes, entonces solo Pista y Disponible aparecen y se exigen cada día del
  período que pertenece a ese calendario.

**AC5 — Reportes coherentes**

- Dado ese calendario, cuando se exportan el mensual, el semanal y el Excel o se consultan
  cobertura y carga de trabajo del período, entonces no se muestra una columna, fila,
  hueco o total operativo de Emergencia.

**AC6 — Historial estable**

- Dado un calendario anterior de tres áreas, cuando cambia el interruptor, entonces sus
  asignaciones y reportes históricos siguen mostrando Emergencia.

**AC7 — Transición sin atribuciones**

- Dado un calendario futuro con turnos de Emergencia ya guardados, cuando se prepara la
  activación, entonces se informa al usuario antes de modificarlo y ningún turno se borra,
  convierte o reasigna de forma automática.

## Estado de la transición y trabajo manual pendiente

1. El encargado marca manualmente Pista y/o Disponible para los médicos que correspondan.
2. El encargado asigna manualmente los turnos de Pista y Disponible en la versión 2 de
   enero. No se trasladaron ni asignaron turnos automáticamente.
3. La versión 1 es una copia histórica del borrador, **no un calendario aprobado**. Sus
   22 turnos se consultan y exportan en solo lectura con las tres áreas. El calendario de
   diciembre conserva tres turnos de los nueve médicos en los días 1–3 de enero.

La migración `20261221_0047` guarda la política de áreas por versión. En Neon `main`, enero
de 2027 tiene la versión 1 archivada con 22 turnos y cuatro semanas, y la versión 2
operativa en borrador con cero turnos y cuatro semanas. El interruptor para calendarios
nuevos está en `pista_disponible`. Permanecen 301 asignaciones totales, nueve médicos
informativos y 67 de calendario. Railway y Vercel publicaron el commit `8be1fc3`.

## Changelog

| Version | Fecha | Issue | Trigger | Resumen |
|---|---|---|---|---|
| 1.0.0 | 2026-12-21 | — | Nuevo requerimiento | Se documenta el modo de dos áreas, el padrón informativo de nueve médicos, la selección manual de habilitaciones y la transición con historial preservado. Sin implementación. |
| 1.1.0 | 2026-12-21 | — | Confirmaciones del usuario | Se registra la conciliación de los nueve médicos y enero de 2027 como primer período. Sin implementación ni cambios de datos. |
| 1.2.0 | 2026-12-21 | — | Transición autorizada | Se verificó un respaldo restaurable y una copia adicional; se aplicó la migración `20261221_0046` a Neon `main`. La lectura actual detectó turnos futuros que requieren decisión antes de clasificar y activar. |
| 1.3.0 | 2026-12-21 | — | Decisión sobre turnos | El usuario pidió conservar todos los turnos; se clasificaron los nueve con auditoría. La activación espera resolver los ocho turnos de Emergencia del borrador de enero; el despliegue espera autorización aparte. |
| 1.4.0 | 2026-12-21 | — | Despliegue autorizado | Se autorizó publicar el código conservando los turnos y enero de 2027 como inicio previsto. El interruptor permanece apagado hasta resolver el borrador de enero. |
| 1.5.0 | 2026-12-21 | — | Despliegue verificado | Commit `d5bd7d8` publicado en `master`; Vercel `READY`, Railway `SUCCESS`, API y conexión a Neon saludables. Enero conserva 22 asignaciones y ocho de Emergencia; el modo de dos áreas continúa pendiente. |
| 1.6.0 | 2026-12-21 | — | Transición de enero autorizada | La versión 1 quedó archivada con sus 22 turnos; se abrió la versión 2 vacía para Pista y Disponible y se activó el interruptor para nuevos calendarios. |
