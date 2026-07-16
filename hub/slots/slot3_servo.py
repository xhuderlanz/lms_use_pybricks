# slot3_servo.py — Slot 3: control servo LMS (GPIO 21)
# LEFT = -90°  |  RIGHT = +90°  |  BLUETOOTH = centro (0°)
# Orden comandos: ping, servo (igual que main_servo.py en LMS)

from pybricks.parameters import Port, Button, Color, Icon
from pybricks.hubs import PrimeHub
from pybricks.tools import wait

from lms_connect import conectar_lms

hub = PrimeHub()
MAX_SEGUNDOS = 60

ANGULO_MIN = -90
ANGULO_MAX = 90
angulo = 0


def mostrar_angulo(a):
    if a < 0:
        hub.display.char("L")
    elif a > 0:
        hub.display.char("R")
    else:
        hub.display.number(0)


hub.light.on(Color.ORANGE)
hub.display.number(0)
p = None

for s in range(1, MAX_SEGUNDOS + 1):
    hub.display.number(s)
    hub.light.on(Color.ORANGE)
    try:
        p = conectar_lms(Port.A, hasta="servo", max_intentos=1)
        break
    except OSError:
        wait(1000)

if p is None:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    wait(3000)
    raise OSError("Sin LMS en Port.A")

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(2000)

p.call("ping")
p.call("servo", 0)
mostrar_angulo(0)

while True:
    botones = hub.buttons.pressed()
    cambio = False

    if Button.LEFT in botones:
        angulo = ANGULO_MIN
        cambio = True

    if Button.RIGHT in botones:
        angulo = ANGULO_MAX
        cambio = True

    if Button.BLUETOOTH in botones:
        angulo = 0
        cambio = True

    if cambio:
        p.call("servo", angulo)
        mostrar_angulo(angulo)
        hub.light.blink(Color.GREEN, [100, 100])
        wait(300)

    wait(50)
