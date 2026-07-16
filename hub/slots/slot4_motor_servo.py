# slot4_motor_servo.py — Slot 4: motor en Port B controla servo LMS (GPIO 21)
# Port A = LMS-ESP32  |  Port B = motor como entrada de ángulo
# Gira el motor a mano: ángulo invertido para mismo sentido físico (-90° … +90°)
# BLUETOOTH = poner motor y servo en 0°
#
# Multitask: PUPRemoteHub y Motor deben crearse ANTES de run_task().

from pupremote_hub import PUPRemoteHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Button, Color, Icon
from pybricks.hubs import PrimeHub
from pybricks.tools import wait, multitask, run_task

from lms_connect import conectar_lms

hub = PrimeHub()
MAX_SEGUNDOS = 60
ANGULO_MIN, ANGULO_MAX, UMBRAL = -90, 90, 2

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

motor = Motor(Port.B)
motor.reset_angle(0)

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(1000)

p.call("ping")
p.call("servo", 0)
hub.display.number(0)


async def motor_a_servo():
    angulo_enviado = 0

    while True:
        if Button.BLUETOOTH in hub.buttons.pressed():
            motor.reset_angle(0)
            angulo_enviado = 0
            await p.call_multitask("servo", 0)
            hub.display.number(0)
            hub.light.blink(Color.GREEN, [100, 100])
            await wait(300)

        angulo_servo = max(
            ANGULO_MIN,
            min(ANGULO_MAX, -motor.angle()),
        )

        if abs(angulo_servo - angulo_enviado) >= UMBRAL:
            await p.call_multitask("servo", angulo_servo)
            angulo_enviado = angulo_servo
            hub.display.number(angulo_servo)

        await wait(50)


async def main():
    await multitask(
        p.process_async(),
        motor_a_servo(),
    )


run_task(main())
