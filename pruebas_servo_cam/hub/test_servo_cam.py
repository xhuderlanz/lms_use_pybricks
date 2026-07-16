# test_servo_cam.py — vision + servo + motor B, TOLERANTE a desconexiones (LMS Port A)
# Requiere: pupremote_hub.py, lms_io.py
# LMS: pruebas_servo_cam/lms/main_test_servo_cam.py
#
# Tareas en multitask (independientes; ninguna detiene a las demas):
#   1) tarea_vision()   — lee zona/naranja/morado de la LMS/OpenMV
#   2) tarea_servo()    — mueve el servo segun la ultima zona leida
#   3) tarea_motor_b()  — motor Port B oscilando 90 <-> -90, AJENO a la LMS
#   4) lms_io.watchdog()— unico responsable de reconectar y de process_async()
#   5) tarea_salida()   — BLUETOOTH para terminar todo limpiamente
#
# Si se desconecta el cable de la LMS o de la camara (ENODEV) o el enlace se
# vuelve lento/inestable (TIMEOUT), el programa NO se detiene: tarea_vision y
# tarea_servo lo reportan y esperan; lms_io.watchdog() reconecta solo; el
# motor de Port B sigue oscilando sin importar el estado de la LMS.
#
# NO contiene logica de mision (navegacion, disparo, rampas). Solo pruebas.

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Button, Color, Icon, Stop
from pybricks.tools import multitask, run_task, wait

import lms_io

hub = PrimeHub()
motor_b = Motor(Port.B)
motor_b.reset_angle(0)

hub.light.on(Color.ORANGE)

try:
    lms_io.conectar(Port.A, max_intentos=60,
                    on_intento=lambda n: hub.display.number(n % 100))
except OSError:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    raise

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
print("Ping LMS:", lms_io.ping())

# ---- Estado compartido entre tareas (multitask cooperativo: sin locks) ----
_zona = 0
_naranja = 0
_morado = 0
_cam_enlace = 0      # 0=nunca, 1=OK, 2=caido (estado del tramo OpenMV, no de la LMS)
_activo = True       # False => todas las tareas de este test salen

SERVO_SPAN = 180
UMBRAL_ANGULO = 2
VISION_MS = 300
SERVO_MS = 80
ESPERA_FALLO_MS = 500
MOTOR_ANGULO = 90
MOTOR_VELOCIDAD = 300  # deg/s
MOTOR_ESPERA_FALLO_MS = 500

_ESTADO_CAM_TXT = {0: "SIN RESPUESTA", 1: "OK", 2: "CAIDO"}

# Colores de luz segun el estado de lms_io (para ver el enlace de un vistazo).
_COLOR_POR_ESTADO = {
    lms_io.EST_OK: Color.GREEN,
    lms_io.EST_RECUPERADA: Color.GREEN,
    lms_io.EST_TIMEOUT: Color.ORANGE,
    lms_io.EST_ENODEV: Color.RED,
    lms_io.EST_RECONECTANDO: Color.ORANGE,
}
lms_io.set_on_cambio_estado(
    lambda nuevo: hub.light.on(_COLOR_POR_ESTADO.get(nuevo, Color.RED))
)


def zona_a_angulo(zona):
    """Mapeo trivial zona 1..8 -> 0..180. Zona 0 = servo en 0."""
    if zona <= 0:
        return 0
    return (zona - 1) * SERVO_SPAN // 7


async def tarea_vision():
    """Tarea 1: lee la camara via LMS. SIEMPRE reintenta (no se queda
    esperando a que otra tarea confirme la recuperacion): en cuanto la
    llamada vuelve a funcionar, lms_io la marca OK/RECUPERADA por su cuenta."""
    global _zona, _naranja, _morado, _cam_enlace
    while _activo:
        try:
            _zona, _naranja, _morado = await lms_io.get_vision_data()
            _cam_enlace = await lms_io.get_vision_status()
            hub.display.number(_zona)
            print("Cam zona=%d N=%d M=%d [openmv:%s] [lms:%s]"
                  % (_zona, _naranja, _morado,
                     _ESTADO_CAM_TXT.get(_cam_enlace, _cam_enlace), lms_io.estado()))
        except OSError as e:
            # lms_io ya clasifico y marco el estado (ENODEV/TIMEOUT). No se
            # detiene: se reintenta despues de una pausa, sin acumular fallos.
            print("Cam: enlace caido (%s):" % lms_io.estado(), e)
            await wait(ESPERA_FALLO_MS)
            continue
        await wait(VISION_MS)


async def tarea_servo():
    """Tarea 2: mueve el servo segun la ultima zona leida (solo si cambia).
    SIEMPRE reintenta, igual que tarea_vision (ver comentario ahi)."""
    angulo_enviado = -999
    while _activo:
        ang = zona_a_angulo(_zona)
        if abs(ang - angulo_enviado) >= UMBRAL_ANGULO:
            try:
                await lms_io.set_servo_angle(ang)
                angulo_enviado = ang
                print("Servo ->", ang, "(zona=%d)" % _zona)
            except OSError as e:
                print("Servo: enlace caido (%s):" % lms_io.estado(), e)
                angulo_enviado = -999  # al recuperar, forzar reenvio del angulo
                await wait(ESPERA_FALLO_MS)
                continue
        await wait(SERVO_MS)


async def tarea_motor_b():
    """Tarea 3: motor de Port B oscilando 90 <-> -90 en bucle. Totalmente
    AJENO a la LMS: sigue funcionando aunque la camara/LMS fallen. Si el
    propio motor se desconecta (ENODEV en Port B), se reporta y se reintenta
    sin tumbar el programa."""
    objetivo = MOTOR_ANGULO
    while _activo:
        try:
            await motor_b.run_target(MOTOR_VELOCIDAD, objetivo, then=Stop.HOLD)
            print("Motor B ->", objetivo)
            objetivo = -objetivo
        except OSError as e:
            print("Motor B: dispositivo no disponible:", e)
            await wait(MOTOR_ESPERA_FALLO_MS)


async def tarea_salida():
    """BLUETOOTH = termina todas las tareas limpiamente."""
    global _activo
    while _activo:
        if Button.BLUETOOTH in hub.buttons.pressed():
            _activo = False
            print("Salida pedida (BLUETOOTH).")
            hub.display.icon(Icon.FALSE)
            if lms_io.esta_ok():
                try:
                    await lms_io.set_servo_angle(0)
                except OSError:
                    pass
            return
        await wait(100)


async def main():
    print("== Vision + servo + motor B, tolerante a desconexiones ==")
    print("Pulsa BLUETOOTH para salir.")
    print("Si se cae el cable de la LMS/camara, el motor B sigue oscilando")
    print("y el resto se recupera solo cuando vuelva a conectarse.")
    # race=True: al salir de tarea_salida, se cancelan las demas.
    await multitask(
        lms_io.watchdog(),
        tarea_vision(),
        tarea_servo(),
        tarea_motor_b(),
        tarea_salida(),
        race=True,
    )
    print("Test terminado.")


run_task(main())
