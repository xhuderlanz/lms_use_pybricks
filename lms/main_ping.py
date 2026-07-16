# Ping minimo — subir como main.py para probar conexion
from pupremote import PUPRemoteSensor

def ping():
    return "pong"

p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")

print("=== LMS ping listo ===")

while True:
    p.process()
