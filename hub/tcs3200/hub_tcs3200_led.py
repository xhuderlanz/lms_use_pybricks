# Hub: deteccion TCS3200 — pide color clasificado a la LMS
# Requiere: pupremote_hub.py, lms_connect.py
# LMS: lms/main_unificado.py
#
# Luz naranja = pelota naranja | Luz magenta = pelota morada | Blanco = nada

from pybricks.hubs import PrimeHub
from pybricks.parameters import Port, Color, Icon
from pybricks.tools import wait

from lms_connect import conectar_lms

hub = PrimeHub()

COLOR_NONE = 0
COLOR_ORANGE = 1
COLOR_PURPLE = 2

hub.light.on(Color.ORANGE)

try:
  p = conectar_lms(
    Port.A,
    hasta="color",
    max_intentos=120,
    on_intento=lambda n: hub.display.number((n // 4) % 9 + 1) if n % 4 == 0 else None,
  )
except OSError:
  hub.display.icon(Icon.SAD)
  hub.light.on(Color.RED)
  raise

hub.display.icon(Icon.HAPPY)
print("Ping:", p.call("ping"))
print("Modo deteccion — pidiendo color()")

ultimo = -1

while True:
  color = p.call("color")

  if color != ultimo:
    ultimo = color
    if color == COLOR_ORANGE:
      hub.light.on(Color.ORANGE)
      hub.display.char("N")
      print("Naranja")
    elif color == COLOR_PURPLE:
      hub.light.on(Color.MAGENTA)
      hub.display.char("M")
      print("Morado")
    else:
      hub.light.on(Color.WHITE)
      hub.display.char("-")
      print("Ninguno")

  wait(80)
