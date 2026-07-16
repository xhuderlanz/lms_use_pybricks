# Hub: calibracion TCS3200 — pide valores RGB a la LMS
# Requiere: pupremote_hub.py, lms_connect.py
# LMS: lms/main_unificado.py

from pybricks.hubs import PrimeHub
from pybricks.parameters import Port, Color, Icon
from pybricks.tools import wait

from lms_connect import conectar_lms

hub = PrimeHub()

hub.light.on(Color.ORANGE)

try:
  p = conectar_lms(
    Port.A,
    hasta="rgb",
    max_intentos=120,
    on_intento=lambda n: hub.display.number((n // 4) % 9 + 1) if n % 4 == 0 else None,
  )
except OSError:
  hub.display.icon(Icon.SAD)
  hub.light.on(Color.RED)
  raise

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
print("Ping:", p.call("ping"))
print("Modo calibracion — pidiendo rgb()")
print("R G B | r% g% b%")

paso = 0

while True:
  r, g, b = p.call("rgb")
  total = r + g + b
  if total > 0:
    rn = r * 100 // total
    gn = g * 100 // total
    bn = b * 100 // total
  else:
    rn = gn = bn = 0

  print(r, g, b, "|", rn, gn, bn)

  if paso == 0:
    hub.display.number(min(99, r // 10))
  elif paso == 1:
    hub.display.number(min(99, g // 10))
  else:
    hub.display.number(min(99, b // 10))
  paso = (paso + 1) % 3

  wait(400)
