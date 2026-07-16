# Calibración TCS3200 por USB (sin hub)
#
# Cables: VCC rojo | GND chocolate | S0 amarillo GPIO22 | S1 gris GPIO32
#         S2 blanco GPIO26 | S3 verde GPIO27 | OUT azul GPIO20
#
# Ejecutar:
#   mpremote connect /dev/ttyUSB0 cp lms/lib/tcs3200.py :
#   mpremote connect /dev/ttyUSB0 run lms/tests/test_tcs3200_calib.py
#
# Apunta el sensor a naranja y anota R,G,B y ratios.
# Repite con morado. Usa esos valores en lms/main_tcs3200.py

from time import sleep
from tcs3200 import TCS3200

sensor = TCS3200()

print("=== Calibracion TCS3200 ===")
print("Ctrl+C para salir")
print("R    G    B    C   |  r%   g%   b%  total")
print("-" * 48)

while True:
  r, g, b, c = sensor.read_all()
  rn, gn, bn, total = sensor.ratios(r, g, b)
  print(
    "{:4d} {:4d} {:4d} {:4d} | {:4.0f} {:4.0f} {:4.0f} {:4d}".format(
      r, g, b, c,
      rn * 100, gn * 100, bn * 100, total,
    )
  )
  sleep(0.5)
