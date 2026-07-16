# tcs_io.py — API hub para LMS con servo + TCS3200
#
# Nombre distinto de lms_io.py (camF / servo_cam) para no mezclarlos
# en el mismo proyecto Pybricks.
#
# Requiere: pupremote_hub.py, lms_connect.py
# LMS: lms/main_unificado.py  (./scripts/subir_unificado.sh + RESET)
#
# Orden modos (FIJO): 0=ping  1=servo  2=rgb  3=color
#
# Cableado LMS:
#   Servo señal = GPIO 21  (ángulo -90..90)
#   TCS3200: VCC 3.3V | GND | S0=22 | S1=32 | S2=26 | S3=27 | OUT=20
#
# Uso:
#   import tcs_io
#   tcs_io.conectar()
#   tcs_io.ping()
#   tcs_io.set_servo(0)
#   print(tcs_io.get_rgb())
#   print(tcs_io.get_color())

from pybricks.parameters import Port

from lms_connect import conectar_lms

SERVO_MIN = -90
SERVO_MAX = 90

COLOR_NONE = 0
COLOR_ORANGE = 1
COLOR_PURPLE = 2

COLOR_NOMBRE = {
    COLOR_NONE: "ninguno",
    COLOR_ORANGE: "naranja",
    COLOR_PURPLE: "morado",
}

_enlace = None


def conectar(port=Port.A, max_intentos=60, on_intento=None):
    """Conecta a la LMS y registra ping|servo|rgb|color. Una vez al inicio."""
    global _enlace
    _enlace = conectar_lms(
        port,
        hasta="color",
        max_intentos=max_intentos,
        on_intento=on_intento,
    )
    return _enlace


def _require():
    if _enlace is None:
        raise RuntimeError("Llama conectar() antes")
    return _enlace


def ping():
    """Comprueba el enlace. Devuelve la respuesta de la LMS (p.ej. 'ok')."""
    return _require().call("ping")


def set_servo(angle):
    """Mueve el servo a angle (°). Rango SERVO_MIN..SERVO_MAX. Devuelve el ángulo aplicado."""
    a = int(angle)
    if a < SERVO_MIN:
        a = SERVO_MIN
    elif a > SERVO_MAX:
        a = SERVO_MAX
    return _require().call("servo", a)


def get_rgb():
    """Lee el TCS3200. Devuelve (r, g, b) como conteos de pulsos."""
    return _require().call("rgb")


def get_color():
    """Color clasificado en la LMS: 0=ninguno, 1=naranja, 2=morado."""
    return _require().call("color")


def color_nombre(codigo=None):
    """Nombre legible del código (o llama get_color() si no se pasa codigo)."""
    if codigo is None:
        codigo = get_color()
    return COLOR_NOMBRE.get(int(codigo), "?")
