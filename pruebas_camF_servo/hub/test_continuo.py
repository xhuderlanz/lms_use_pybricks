# test_continuo.py — vision (Port F) + servo (Port A, via LMS) + motor B, TOLERANTE
# a desconexiones de CUALQUIERA de los dos enlaces PUPRemote de forma independiente.
#
# Requiere: pupremote_hub.py, vision_io.py, lms_io.py
# OpenMV: pruebas_camF_servo/openmv/deteccion_rampa_portF.py  (Port F, canal 'cam')
# LMS:    pruebas_camF_servo/lms/main_servo_only.py           (Port A, modos ping/servo)
#
# Tareas en multitask (independientes; ninguna detiene a las demas):
#   1) tarea_vision()      — lee zona/naranja/morado directo de la OpenMV (Port F)
#   2) tarea_servo()       — mueve el servo de la LMS (Port A) segun la ultima zona leida
#   3) tarea_motor_b()     — motor Port B oscilando 90 <-> -90, AJENO a ambos enlaces
#   4) vision_io.watchdog()— unico responsable de reconectar el enlace de Port F
#   5) lms_io.watchdog()   — unico responsable de reconectar el enlace de Port A
#   6) tarea_salida()      — BLUETOOTH para terminar todo limpiamente
#
# Si se desconecta el cable de Port F (OpenMV) o el de Port A (LMS), o cualquiera
# de los dos enlaces se pone lento/inestable, el programa NO se detiene: cada
# tarea lo reporta y espera; el watchdog correspondiente reconecta solo; el motor
# de Port B sigue oscilando sin importar el estado de ninguno de los dos enlaces.
# Los dos enlaces son completamente independientes entre si: Port F caido no
# afecta a Port A y viceversa.
#
# NO contiene logica de mision (navegacion, disparo, rampas). Solo pruebas.

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Button, Color, Icon, Stop
from pybricks.tools import multitask, run_task, wait

import vision_io
import lms_io

hub = PrimeHub()
motor_b = Motor(Port.B)
motor_b.reset_angle(0)

hub.light.on(Color.ORANGE)

try:
    vision_io.conectar(Port.F, max_intentos=60,
                        on_intento=lambda n: hub.display.number(n % 100))
except OSError:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    raise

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
_activo = True  # False => todas las tareas de este test salen

SERVO_SPAN = 180
UMBRAL_ANGULO = 2
VISION_MS = 300
SERVO_MS = 80
ESPERA_FALLO_MS = 500
MOTOR_ANGULO = 90
MOTOR_VELOCIDAD = 300  # deg/s
MOTOR_ESPERA_FALLO_MS = 500

# Colores de luz segun el PEOR estado de los dos enlaces (para ver de un
# vistazo si algo esta caido, sin importar cual de los dos sea).
_COLOR_POR_ESTADO = {
    "OK": Color.GREEN,
    "RECUPERADA": Color.GREEN,
    "TIMEOUT": Color.ORANGE,
    "ENODEV": Color.RED,
    "RECONECTANDO": Color.ORANGE,
}
_PRIORIDAD_COLOR = {Color.GREEN: 0, Color.ORANGE: 1, Color.RED: 2}


def _actualizar_luz(_ignorado=None):
    color_f = _COLOR_POR_ESTADO.get(vision_io.estado(), Color.RED)
    color_a = _COLOR_POR_ESTADO.get(lms_io.estado(), Color.RED)
    peor = color_f if _PRIORIDAD_COLOR[color_f] >= _PRIORIDAD_COLOR[color_a] else color_a
    hub.light.on(peor)


vision_io.set_on_cambio_estado(_actualizar_luz)
lms_io.set_on_cambio_estado(_actualizar_luz)


def zona_a_angulo(zona):
    """Mapeo trivial zona 1..8 -> 0..180. Zona 0 = servo en 0."""
    if zona <= 0:
        return 0
    return (zona - 1) * SERVO_SPAN // 7


async def tarea_vision():
    """Tarea 1: lee la camara DIRECTO de Port F (sin pasar por la LMS).
    SIEMPRE reintenta (no se queda esperando a que otra tarea confirme la
    recuperacion): en cuanto la llamada vuelve a funcionar, vision_io la
    marca OK/RECUPERADA por su cuenta."""
    global _zona, _naranja, _morado
    while _activo:
        try:
            _zona, _naranja, _morado = await vision_io.get_vision_data()
            print("Cam zona=%d N=%d M=%d [%s]" % (_zona, _naranja, _morado, vision_io.estado()))
        except OSError as e:
            # vision_io ya clasifico y marco el estado (ENODEV/TIMEOUT). No se
            # detiene: se reintenta despues de una pausa, sin acumular fallos.
            print("Cam: enlace caido (%s):" % vision_io.estado(), e)
            await wait(ESPERA_FALLO_MS)
            continue
        await wait(VISION_MS)


async def tarea_servo():
    """Tarea 2: mueve el servo de la LMS (Port A) segun la ultima zona leida
    de Port F (solo si cambia). SIEMPRE reintenta, igual que tarea_vision.
    Este enlace (Port A) es independiente del de la camara (Port F): si la
    camara cae, el ultimo angulo conocido se mantiene; si Port A cae, la
    lectura de camara sigue funcionando igual."""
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
    AJENO a los dos enlaces PUPRemote (Port F y Port A): sigue funcionando
    aunque la camara y/o la LMS fallen. Si el propio motor se desconecta
    (ENODEV en Port B), se reporta y se reintenta sin tumbar el programa."""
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
    print("== Vision (Port F) + servo (Port A) + motor B, tolerante a desconexiones ==")
    print("Pulsa BLUETOOTH para salir.")
    print("Port F (camara) y Port A (LMS/servo) son independientes: si se cae")
    print("cualquiera de los dos, el motor B sigue oscilando y el resto se")
    print("recupera solo cuando el cable vuelva a conectarse.")
    # race=True: al salir de tarea_salida, se cancelan las demas.
    await multitask(
        vision_io.watchdog(),
        lms_io.watchdog(),
        tarea_vision(),
        tarea_servo(),
        tarea_motor_b(),
        tarea_salida(),
        race=True,
    )
    print("Test terminado.")


run_task(main())
