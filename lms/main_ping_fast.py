# main.py — ping minimo, arranque rapido (sin prints)
from pupremote import PUPRemoteSensor

def ping():
    return "pong"

p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")

while True:
    p.process()
