# LMS TEST: servo (0-180) + cam (SerialTalk real hacia OpenMV) — DIAGNOSTICO
# Subir como main.py a la LMS (independiente de lms/main_unificado.py).
#
# !!! NO EJECUTAR EN EL HUB PYBRICKS !!!
# Este archivo es firmware MICROPYTHON de la LMS-ESP32.
# En el hub NO existe 'machine' -> ImportError: no module named 'machine'.
# En el hub debes correr: pruebas_servo_cam/hub/test_servo_cam.py (+ lms_io.py).
# Subida correcta:
#   ./scripts/subir_test_servo_cam.sh /dev/ttyUSB0
#   (LMS por USB; luego RESET; luego programa del hub)
#
# ARQUITECTURA (OpenMV conectada UNICAMENTE a esta LMS, nunca al hub):
#   OpenMV --UART/SerialTalk--> LMS --PUPRemote/Port A--> Hub
#
# Orden de modos (FIJO — el hub debe registrar EXACTAMENTE el mismo orden):
#   0 = ping
#   1 = servo   (angulo 0-180, byte SIN signo "B")
#   2 = cam     (zona, naranja, morado)  <-- pide los datos a la OpenMV
#
# IMPORTANTE: con power=True, PUPRemote exige nombre de modo <= 5 chars.
# Por eso el comando hacia el hub se llama "cam" (NO "vision").
#
# GPIOs header fisico: 13,15,14,12,26,27,32,33,0,2,20,19,22,21
#   Servo  = GPIO 21
#   OpenMV = GPIO 33 TX / GPIO 19 RX
#
# serialtalk NO viene de fabrica; instalar UNA vez:
#   mpremote connect /dev/ttyUSB0 mip install github:antonvh/SerialTalk
#
# CAUSA RAIZ (confirmada en hardware, ver diagnostico):
#   pupremote/lpf2 usa internamente machine.UART(2, tx=7, rx=8) para el
#   enlace con el hub. La version anterior de este archivo abria la camara
#   con machine.UART(2, tx=33, rx=19) -> AMBOS pedian el MISMO periferico
#   fisico UART2 del ESP32. Quien se inicializa ULTIMO (aqui, PUPRemoteSensor,
#   mas abajo) "gana" el mapeo de pines en la matriz GPIO del ESP32, dejando
#   al objeto _cam_uart escribiendo/leyendo por error en los pines 7/8 del
#   hub (nunca llega a la OpenMV) y ensuciando el propio protocolo LPF2 del
#   hub -> por eso siempre (0,0,0) y por eso la LMS terminaba "apagandose".
#   FIX: la camara usa UART(1), un periferico distinto y libre en el ESP32.

from machine import UART
from pupremote import PUPRemoteSensor
from servo import Servo
from utime import ticks_ms, ticks_diff

SERVO_GPIO = 21
OPENMV_UART_ID = 1    # NUNCA usar 2: lo ocupa pupremote/lpf2 (hub, pines 7/8)
OPENMV_UART_TX = 33   # LMS TX  -> OpenMV P5 (RX)
OPENMV_UART_RX = 19   # LMS RX  <- OpenMV P4 (TX)
OPENMV_BAUDRATE = 115200
# Margen de sobra: PUPRemote hace heartbeat con el hub cada 1000ms
# (lpf2.HEARTBEAT_PERIOD). 300ms de bloqueo aqui no lo pone en riesgo,
# y le da tiempo a la OpenMV a llegar a su st.process_uart() aunque este
# a mitad de un frame de deteccion.
OPENMV_CALL_TIMEOUT_MS = 300
OPENMV_RETRY_MS = 400

SERVO_MIN_ANGLE = 0
SERVO_MAX_ANGLE = 180

s = Servo(SERVO_GPIO, min_pulse=500, max_pulse=2500,
          min_angle=SERVO_MIN_ANGLE, max_angle=SERVO_MAX_ANGLE)

_cam_link = None
try:
    from serialtalk import SerialTalk
    _cam_uart = UART(OPENMV_UART_ID, baudrate=OPENMV_BAUDRATE, timeout=1,
                      tx=OPENMV_UART_TX, rx=OPENMV_UART_RX)
    _cam_link = SerialTalk(_cam_uart, timeout=OPENMV_CALL_TIMEOUT_MS)
except Exception as e:
    print("AVISO: SerialTalk/UART camara no disponible (%s)." % e)
    print("       ping/servo siguen funcionando; cam() devolvera (0,0,0).")

_ultima_cam = (0, 0, 0)
_ultimo_intento_cam_ms = 0
_openmv_ok = False          # True solo si get_all respondio bien al menos 1 vez
_openmv_conectado_nunca = False  # distingue "jamas contesto" de "se cayo"
_fallos_consecutivos = 0
_DEBUG_CADA_N_FALLOS = 5    # no imprimir en cada fallo: saturaria el UART/REPL


def ping():
    return "ok"


def servo(angle):
    if angle < SERVO_MIN_ANGLE:
        angle = SERVO_MIN_ANGLE
    elif angle > SERVO_MAX_ANGLE:
        angle = SERVO_MAX_ANGLE
    s.angle(angle)
    return angle


def cam():
    # Debe devolver RAPIDO: un bloqueo largo corta PUPRemote/5V del hub.
    global _ultima_cam, _ultimo_intento_cam_ms, _openmv_ok
    global _openmv_conectado_nunca, _fallos_consecutivos
    if _cam_link is None:
        return _ultima_cam

    ahora = ticks_ms()
    if (not _openmv_ok) and ticks_diff(ahora, _ultimo_intento_cam_ms) < OPENMV_RETRY_MS:
        return _ultima_cam

    _ultimo_intento_cam_ms = ahora
    try:
        nombre, dato = _cam_link.call("get_all")
        if nombre == "get_allack" and dato is not None:
            zona, naranja, morado = dato
            _ultima_cam = (zona, naranja, morado)
            if not _openmv_ok:
                print("cam(): OpenMV OK (recupero enlace tras %d fallo(s))"
                      % _fallos_consecutivos)
            _openmv_ok = True
            _openmv_conectado_nunca = True
            _fallos_consecutivos = 0
        else:
            # Respuesta SI llego, pero con nombre/formato inesperado.
            # Distinto de un timeout: aqui hubo bytes en el UART.
            _openmv_ok = False
            _fallos_consecutivos += 1
            if _fallos_consecutivos % _DEBUG_CADA_N_FALLOS == 1:
                print("cam(): respuesta INVALIDA de OpenMV (nombre=%r, fallos=%d)"
                      % (nombre, _fallos_consecutivos))
    except Exception as e:
        # Timeout de SerialTalk u otro error de UART: NUNCA llego respuesta.
        _openmv_ok = False
        _fallos_consecutivos += 1
        if _fallos_consecutivos % _DEBUG_CADA_N_FALLOS == 1:
            print("cam(): SIN RESPUESTA de OpenMV (%s, fallos=%d, nunca_conecto=%s)"
                  % (e, _fallos_consecutivos, not _openmv_conectado_nunca))
    return _ultima_cam


def camst():
    """Estado del enlace con la OpenMV, para distinguir de un (0,0,0) real:
    0 = nunca hubo respuesta valida (revisar cableado/firmware OpenMV)
    1 = enlace OK ahora mismo (el ultimo get_all funciono)
    2 = enlace caido pero YA funciono antes (revisar por que se corto)
    """
    if _cam_link is None or not _openmv_conectado_nunca:
        return 0
    return 1 if _openmv_ok else 2


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")
p.add_command("servo", to_hub_fmt="B", from_hub_fmt="B")
p.add_command("cam", to_hub_fmt="BBB")
p.add_command("camst", to_hub_fmt="B")

print("LMS TEST: ping | servo(GPIO%d, 0-180) | cam(OpenMV UART(%d) tx=%d/rx=%d)"
      % (SERVO_GPIO, OPENMV_UART_ID, OPENMV_UART_TX, OPENMV_UART_RX))

while True:
    p.process()
