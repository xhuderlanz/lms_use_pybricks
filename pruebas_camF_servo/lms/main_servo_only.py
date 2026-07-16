# main_servo_only.py — LMS: SOLO servo (sin camara, sin UART, sin SerialTalk)
# Subir como main.py a la LMS-ESP32 (independiente de otros firmwares del repo).
#
# !!! NO EJECUTAR EN EL HUB PYBRICKS !!!
# Este archivo es firmware MICROPYTHON de la LMS-ESP32.
# En el hub NO existe 'pupremote'/'servo' (modulos de la LMS) -> ImportError.
# En el hub debes correr: pruebas_camF_servo/hub/test_continuo.py (+ lms_io.py).
#
# ARQUITECTURA (camara directa al hub, LMS solo mueve el servo):
#   OpenMV --PUPRemote--> Hub Port F   (vision; ver openmv/deteccion_rampa_portF.py)
#   LMS    --PUPRemote--> Hub Port A   (SOLO servo)
#   Motor LEGO          --> Hub Port B (oscila 90 <-> -90)
#
# Por que "solo servo": en pruebas_servo_cam, OpenMV + LMS + servo compartian
# el mismo Port A y saturaban el presupuesto de corriente del puerto -> la LMS
# se apagaba (brownout). Al sacar la camara a su propio puerto (F), Port A
# solo alimenta LMS + servo, que es una carga mucho mas liviana.
#
# Orden de modos (FIJO — el hub debe registrar EXACTAMENTE el mismo orden):
#   0 = ping
#   1 = servo   (angulo 0-180, byte SIN signo "B")
#
# GPIO servo = 21 (header LMS-ESP32 v2, mismo pin que el resto del repo).
# Subida: ./scripts/subir_lms.sh /dev/ttyUSB0  (o mpremote a mano)

from pupremote import PUPRemoteSensor
from servo import Servo

SERVO_GPIO = 21
SERVO_MIN_ANGLE = 0
SERVO_MAX_ANGLE = 180

s = Servo(SERVO_GPIO, min_pulse=500, max_pulse=2500,
          min_angle=SERVO_MIN_ANGLE, max_angle=SERVO_MAX_ANGLE)


def ping():
    return "ok"


def servo(angle):
    if angle < SERVO_MIN_ANGLE:
        angle = SERVO_MIN_ANGLE
    elif angle > SERVO_MAX_ANGLE:
        angle = SERVO_MAX_ANGLE
    s.angle(angle)
    return angle


# power=True: la LMS le pide 5V/8V al hub por Port A. Con power=True, PUPRemote
# exige nombres de modo <= 5 caracteres (por eso "servo" y no algo mas largo).
p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")
p.add_command("servo", to_hub_fmt="B", from_hub_fmt="B")

print("LMS: ping | servo(GPIO%d, 0-180) -- SOLO servo, sin camara/UART" % SERVO_GPIO)

while True:
    p.process()
