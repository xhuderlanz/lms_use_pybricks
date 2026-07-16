# main.py — ping + servo (GPIO 21)
# Orden modos: 0=ping, 1=servo

from pupremote import PUPRemoteSensor
from servo import Servo

s = Servo(21, min_pulse=500, max_pulse=2500, min_angle=-90, max_angle=90)


def ping():
    return "pong"


def servo(angle):
    s.angle(angle)
    return angle


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")
p.add_command("servo", to_hub_fmt="b", from_hub_fmt="b")

while True:
    p.process()
