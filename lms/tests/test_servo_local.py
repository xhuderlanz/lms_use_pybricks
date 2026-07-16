# Prueba local del servo en GPIO 21 (con USB, sin hub)
# Ejecutar: mpremote connect /dev/ttyUSB0 run lms/tests/test_servo_local.py

from servo import Servo
from time import sleep

s = Servo(21, min_pulse=500, max_pulse=2500, min_angle=-90, max_angle=90)

print("Prueba servo GPIO 21")
for angulo in (0, -90, 90, 0):
    print("Angulo:", angulo)
    s.angle(angulo)
    sleep(1)

print("OK — servo responde")
