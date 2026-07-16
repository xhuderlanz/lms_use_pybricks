# hub_ping.py — arranque en frio SIN USB en la LMS
# La LMS no tiene energia hasta que el hub ejecuta este programa.
# El hub debe reintentar mientras la LMS arranca (puede tardar 15-30 s).

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port
from pybricks.tools import wait

INTENTOS = 120   # 120 x 500 ms = hasta 60 s esperando arranque en frio

print("=== Arranque en frio (sin USB en LMS) ===")
print("Esperando LMS en Port.A...")

p = None
for i in range(INTENTOS):
    try:
        p = PUPRemoteHub(Port.A, max_packet_size=16)
        p.add_command("ping", to_hub_fmt="repr")
        print("CONECTADO en intento", i + 1)
        break
    except OSError:
        if (i + 1) % 4 == 0:
            print("Esperando arranque LMS...", i + 1, "/", INTENTOS)
        wait(500)

if p is None:
    raise OSError("Sin sensor. Revisa cable LEGO y bateria del hub.")

resultado = p.call("ping")
print("Ping:", resultado)

while True:
    wait(1000)
    print("Sigue vivo:", p.call("ping"))
