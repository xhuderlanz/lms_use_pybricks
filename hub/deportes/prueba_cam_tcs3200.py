# Hub: prueba cámara (Port F) + TCS3200 calibración (Port A)
# Requiere: pupremote_hub.py, lms_connect.py, vision_remote.py
# LMS: lms/main_unificado.py

from pybricks.hubs import PrimeHub
from pybricks.parameters import Port, Color, Icon
from pybricks.tools import multitask, run_task, wait

from lms_connect import conectar_lms
from vision_remote import get_vision_data, process_remote

hub = PrimeHub()

hub.light.on(Color.ORANGE)

try:
  lms = conectar_lms(
    Port.A,
    hasta="rgb",
    max_intentos=60,
    on_intento=lambda n: hub.display.number(n),
  )
except OSError:
  hub.display.icon(Icon.SAD)
  hub.light.on(Color.RED)
  raise

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(500)

print("LMS ping:", lms.call("ping"))
print("Cámara + RGB listos.")


async def leer_camara():
  while True:
    try:
      zona, n, m = await get_vision_data()
      print("Cam Zona:", zona, "| N:", n, "| M:", m)
    except Exception as e:
      print("Cam error:", e)
    await wait(250)


async def leer_rgb():
  paso = 0
  while True:
    try:
      r, g, b = await lms.call_multitask("rgb")
      total = r + g + b
      if total > 0:
        rn, gn, bn = r * 100 // total, g * 100 // total, b * 100 // total
      else:
        rn = gn = bn = 0
      print("RGB:", r, g, b, "|", rn, gn, bn, "%")
      hub.display.number(min(99, [r, g, b][paso] // 10))
      paso = (paso + 1) % 3
      hub.light.on(Color.GREEN)
    except Exception as e:
      print("RGB error:", e)
    await wait(400)


async def main():
  await multitask(
    process_remote(),
    lms.process_async(),
    leer_camara(),
    leer_rgb(),
  )


run_task(main())
