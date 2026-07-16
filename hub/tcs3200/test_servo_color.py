# Hub: prueba servo + TCS3200 (lee color, imprime y mueve servo)
#
# Copia al proyecto Pybricks (NO uses el lms_io de camF / servo_cam):
#   pupremote_hub.py, lms_connect.py, tcs_io.py, test_servo_color.py
# LMS (RESET tras subir):
#   ./scripts/subir_unificado.sh /dev/ttyUSB0
#
# Controles (NO uses CENTER: en Pybricks detiene el programa):
#   LEFT/RIGHT — servo -45° / +45°
#   UP         — servo 0°
#   DOWN       — barrido -90→90→0
#   BLUETOOTH  — salir (servo a 0°)
#
# Sin pulsar botones, imprime rgb/color cada ~0.5 s.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Port, Button, Color, Icon
from pybricks.tools import wait

import tcs_io

hub = PrimeHub()
hub.light.on(Color.ORANGE)

try:
    tcs_io.conectar(
        Port.A,
        max_intentos=120,
        on_intento=lambda n: hub.display.number((n // 4) % 9 + 1) if n % 4 == 0 else None,
    )
except OSError:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    raise

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)

print("Ping:", tcs_io.ping())
tcs_io.set_servo(0)
print("Listo. L/R/UP/DOWN=servo | BT=salir (CENTER detiene el programa)")

_angulo = 0
_paso = 0


def _leer_e_imprimir():
    global _paso
    r, g, b = tcs_io.get_rgb()
    codigo = tcs_io.get_color()
    nombre = tcs_io.color_nombre(codigo)
    total = r + g + b
    if total > 0:
        rn = r * 100 // total
        gn = g * 100 // total
        bn = b * 100 // total
    else:
        rn = gn = bn = 0
    print("RGB", r, g, b, "|", rn, gn, bn, "% |", nombre, "(", codigo, ") | servo", _angulo)

    if codigo == tcs_io.COLOR_ORANGE:
        hub.light.on(Color.ORANGE)
    elif codigo == tcs_io.COLOR_PURPLE:
        hub.light.on(Color.MAGENTA)
    else:
        hub.light.on(Color.WHITE)

    if _paso == 0:
        hub.display.number(min(99, r // 10))
    elif _paso == 1:
        hub.display.number(min(99, g // 10))
    else:
        hub.display.number(min(99, b // 10))
    _paso = (_paso + 1) % 3


while True:
    btns = hub.buttons.pressed()

    if Button.BLUETOOTH in btns:
        tcs_io.set_servo(0)
        print("Salida")
        break

    if Button.LEFT in btns:
        _angulo = -45
        tcs_io.set_servo(_angulo)
        print("Servo", _angulo)
        wait(300)
        continue

    if Button.RIGHT in btns:
        _angulo = 45
        tcs_io.set_servo(_angulo)
        print("Servo", _angulo)
        wait(300)
        continue

    if Button.UP in btns:
        _angulo = 0
        tcs_io.set_servo(_angulo)
        print("Servo", _angulo)
        wait(300)
        continue

    if Button.DOWN in btns:
        for a in (-90, -45, 0, 45, 90, 0):
            _angulo = a
            tcs_io.set_servo(_angulo)
            print("Servo", _angulo)
            wait(400)
        continue

    _leer_e_imprimir()
    wait(500)
