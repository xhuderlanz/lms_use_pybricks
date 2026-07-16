# Hub: prueba cámara (Port F) + LMS servo (Port A/B)
# Requiere: pupremote_hub.py, lms_connect.py, vision_remote.py
# LMS: lms/main_unificado.py

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Port, Button, Color, Icon
from pybricks.tools import multitask, run_task, wait

from lms_connect import conectar_lms
from vision_remote import get_vision_data, process_remote

hub = PrimeHub()
ANGULO_MIN, ANGULO_MAX, UMBRAL = -90, 90, 2

hub.light.on(Color.ORANGE)
hub.display.number(0)

try:
  lms = conectar_lms(
    Port.A,
    hasta="servo",
    max_intentos=60,
    on_intento=lambda n: hub.display.number(n),
  )
except OSError:
  hub.display.icon(Icon.SAD)
  hub.light.on(Color.RED)
  wait(3000)
  raise

motor = Motor(Port.B)
motor.reset_angle(0)

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(500)

print("LMS ping:", lms.call("ping"))
lms.call("servo", 0)
print("Cámara + servo listos.")


async def leer_camara():
  errores = 0
  while True:
    try:
      zona, naranja, morado = await get_vision_data()
      errores = 0
      hub.display.number(zona)
      hub.light.on(Color.GREEN)
      print("Cam Zona:", zona, "| N:", naranja, "| M:", morado)
    except Exception as e:
      errores += 1
      hub.display.char("!")
      print("Cam error:", e)
      if errores >= 3:
        hub.light.on(Color.RED)
    await wait(250)


async def motor_a_servo():
  angulo_enviado = 0
  while True:
    if Button.BLUETOOTH in hub.buttons.pressed():
      motor.reset_angle(0)
      angulo_enviado = 0
      await lms.call_multitask("servo", 0)
      hub.light.blink(Color.GREEN, [100, 100])
      await wait(300)

    angulo = max(ANGULO_MIN, min(ANGULO_MAX, -motor.angle()))
    if abs(angulo - angulo_enviado) >= UMBRAL:
      await lms.call_multitask("servo", angulo)
      angulo_enviado = angulo
      print("Servo ->", angulo)

    await wait(50)


async def main():
  await multitask(
    process_remote(),
    lms.process_async(),
    leer_camara(),
    motor_a_servo(),
  )


run_task(main())
