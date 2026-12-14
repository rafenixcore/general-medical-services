# Plan: interruptor general de comunicaciones de Telegram

**Estado:** implementación local terminada; pendiente de configurar y conciliar el entorno donde se use. El usuario aprobó comenzar la implementación. La configuración y los datos de producción no se han modificado.

## Reglas de ejecución

- Priorizar Luna para las tareas delimitadas. Si una tarea requiere que el usuario
  cambie a Sol, avisarle antes de comenzarla y esperar ese cambio.
- Preservar lo que ya funciona: con el interruptor activo, el comportamiento
  actual debe mantenerse. Verificar las rutas, turnos, misiones, avisos y
  confirmaciones existentes con pruebas de regresión antes de dar el trabajo
  por terminado.
- La implementación fue autorizada. No cambiar de modelo sin avisar antes al usuario.

## Objetivo y alcance

Un único interruptor debe detener el bot conversacional y el bot de avisos de
Telegram, incluidos mensajes, recordatorios, confirmaciones automáticas y
escalaciones. Aprobar calendarios, modificar turnos, gestionar misiones y
actualizar el estado de los médicos debe seguir funcionando. Los correos de
cuentas y las alertas internas de la aplicación quedan disponibles. No debe
existir un envío de avisos antiguos al volver a activar Telegram.

## Comportamiento propuesto

- Agregar `FEATURE_TELEGRAM_COMMUNICATIONS`, activo por defecto para conservar
  el comportamiento actual hasta que se configure en `false`. Debe tener el
  mismo valor en la API y en el worker. Los controles existentes
  `FEATURE_TELEGRAM` y `FEATURE_NOTIFICATIONS` conservan sus funciones actuales.
- Con el interruptor apagado, ambos webhooks de Telegram aceptan la petición
  sin responder por Telegram ni modificar vínculos o confirmaciones. También
  se bloquean los envíos directos y el despacho de la cola. No se debe recurrir
  automáticamente a WhatsApp ni a `FakeProvider` para estos avisos.
- Las operaciones de calendarios y misiones continúan. Sus disparadores no
  crean nuevas solicitudes de confirmación automáticas ni avisos pendientes
  mientras Telegram esté apagado. Las acciones de deshacer siguen cancelando
  los registros que correspondan.
- Los trabajos de recordatorios y escalaciones omiten su parte de Telegram.
  El trabajo de reintegro de médicos conserva el recálculo del estado y la
  alerta interna, pero omite el mensaje externo. El vencimiento automático y
  el endpoint manual de procesamiento de confirmaciones no generan alertas
  por solicitudes suspendidas al apagar Telegram.
- El registro histórico de mensajes y confirmaciones ya resueltos permanece
  consultable. La interfaz indica que el canal de Telegram está apagado, sin
  ocultar alertas internas de otras operaciones.

## Garantía contra avisos antiguos

1. Para apagar: detener primero el worker y esperar a que termine cualquier
   envío en curso; activar el interruptor en API y worker antes de reanudarlo.
2. Ejecutar una conciliación idempotente, con vista previa de cantidades, que
   marque como **suprimidos** los avisos Telegram pendientes, programados o
   recuperables de un envío interrumpido. Registrar el motivo y conservar el
   historial de los ya enviados. Cerrar de forma coherente las solicitudes de
   confirmación automáticas que dependían de esos avisos, sin borrar respuestas
   ya registradas.
3. El despachador jamás selecciona registros suprimidos. Reactivar el
   interruptor no cambia su estado ni dispara una recuperación masiva. Solo
   una nueva acción realizada después de la reactivación puede originar un
   aviso nuevo; una reaprobación explícita debe tratarse como tal sin revivir
   automáticamente un aviso antiguo.
4. Para encender: verificar que API y worker tienen el mismo valor y que no
   quedan avisos antiguos elegibles para envío; después reanudar el worker.

## Archivos y comprobaciones previstos

- Configuración y rutas: `backend/app/core/config.py`,
  `backend/app/api/router.py`, `backend/app/api/routes/telegram.py`,
  `backend/app/api/routes/telegram_notification_webhook.py` y
  `backend/app/api/routes/feature_flags.py`.
- Creación, despacho y conciliación: `backend/app/application/notifications/triggers.py`,
  `backend/app/application/notifications/service.py`,
  `backend/app/application/scheduler/jobs.py`, repositorios de notificaciones
  y confirmaciones, y un comando de conciliación con modo de vista previa.
- Pruebas: ambos webhooks no envían ni escriben al estar apagados; aprobación
  de turnos y misiones sigue guardándose; no nacen confirmaciones automáticas
  nuevas; no se envían avisos pendientes ni después de reactivar; las alertas
  internas y el estado de los médicos siguen actualizándose; el modo activo
  mantiene el comportamiento actual.

## Puesta en marcha segura

El interruptor está **activo por defecto**. Agregar `FEATURE_TELEGRAM_COMMUNICATIONS=false`
en la API y en el worker que comparten la misma base de datos. El cambio exige
reiniciar los procesos porque la configuración se lee al arrancar.

1. Detener el worker y esperar los envíos en curso. Mantener la API operativa
   con el interruptor apagado para que Telegram reciba una respuesta correcta
   a los webhooks y no acumule actualizaciones pendientes.
2. Con la API y el worker configurados en `false`, ejecutar desde la raíz del
   proyecto `python -m scripts.reconcile_telegram_communications` para ver la
   cantidad de avisos y confirmaciones abiertos. Confirmar que la consola use
   **la base de datos del entorno previsto** y el mismo interruptor en `false`.
3. Ejecutar `python -m scripts.reconcile_telegram_communications --apply`.
   El comando marca `pending` y `sending` como `suppressed` y cierra las
   confirmaciones automáticas abiertas vinculadas a avisos. Conserva el
   historial de avisos enviados y respuestas ya registradas. Repetir la vista
   previa y comprobar `notices: 0` y `confirmations: 0`.
4. Reiniciar el worker con el interruptor apagado. Sus trabajos de Telegram
   quedan inactivos; el recálculo de licencias y las alertas internas continúan.
5. Antes de reactivar, detener de nuevo el worker, repetir la vista previa y,
   si hay pendientes por cualquier ruta antigua, repetir `--apply`. Verificar
   los dos contadores en cero, configurar la API y el worker en `true`, y
   reiniciarlos. Los registros `suppressed` nunca se reencolan por sí solos.

Si la API estuvo desconectada mientras Telegram seguía enviando webhooks,
comprobar también la cola de actualizaciones de ambos bots en Telegram antes
de reactivar; el interruptor local no borra actualizaciones retenidas fuera
del sistema.

Los archivos ajenos a este cambio que ya estaban modificados en el espacio de
trabajo se conservaron. La activación real del interruptor y la conciliación
de datos del entorno quedan como pasos operativos separados.
