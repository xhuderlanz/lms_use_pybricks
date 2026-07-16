# LMS: firmware unificado — servo + TCS3200 coexisten
# Subir: ./scripts/subir_unificado.sh
#
# Orden modos (FIJO — todos los programas hub deben respetarlo):
#   0=ping  1=servo  2=rgb  3=color
#
# El hub llama solo lo que necesite; no hace falta cambiar firmware.
#
# Cables TCS3200: VCC rojo | GND chocolate | S0 amarillo GPIO22
#                S1 gris GPIO32 | S2 blanco GPIO26 | S3 verde GPIO27 | OUT azul GPIO20
# Servo: GPIO 21

from pupremote import PUPRemoteSensor
from servo import Servo
from tcs3200 import TCS3200

# --- Umbrales TCS3200 (ajustar tras calibrar con p.call("rgb")) ---
MIN_TOTAL = 30
ORANGE_MIN_R = 40
ORANGE_R_RATIO = 0.40
ORANGE_B_RATIO = 0.28
PURPLE_MIN_B = 35
PURPLE_R_RATIO = 0.28
PURPLE_B_RATIO = 0.30
PURPLE_G_RATIO = 0.35

COLOR_NONE = 0
COLOR_ORANGE = 1
COLOR_PURPLE = 2

s = Servo(21, min_pulse=500, max_pulse=2500, min_angle=-90, max_angle=90)
sensor = TCS3200()


def ping():
  return "ok"


def servo(angle):
  s.angle(angle)
  print("servo", angle)
  return angle


def rgb():
  r, g, b = sensor.read_rgb()
  print("rgb", r, g, b)
  return r, g, b


def color():
  r, g, b = sensor.read_rgb()
  c = classify(r, g, b)
  print("color", c, "rgb", r, g, b)
  return c


def classify(r, g, b):
  rn, gn, bn, total = sensor.ratios(r, g, b)
  if total < MIN_TOTAL:
    return COLOR_NONE
  if (
    r >= ORANGE_MIN_R
    and rn >= ORANGE_R_RATIO
    and bn <= ORANGE_B_RATIO
    and r > g
    and g >= b
  ):
    return COLOR_ORANGE
  if (
    b >= PURPLE_MIN_B
    and rn >= PURPLE_R_RATIO
    and bn >= PURPLE_B_RATIO
    and gn <= PURPLE_G_RATIO
  ):
    return COLOR_PURPLE
  return COLOR_NONE


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")
p.add_command("servo", to_hub_fmt="b", from_hub_fmt="b")
p.add_command("rgb", to_hub_fmt="HHH")
p.add_command("color", to_hub_fmt="b")

print("LMS unificado: ping | servo | rgb | color")

while True:
  p.process()
