# slot1_encender.py — Slot 1: encender y mantener la LMS
# Requiere archivo "pupremote_hub" en el proyecto Pybricks

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port, Color, Icon
from pybricks.hubs import PrimeHub
from pybricks.tools import wait

hub = PrimeHub()
MAX_SEGUNDOS = 60

hub.light.on(Color.ORANGE)
hub.display.number(0)

p = None
segundo = 0

for s in range(1, MAX_SEGUNDOS + 1):
    hub.display.number(s)
    hub.light.on(Color.ORANGE)
    try:
        p = PUPRemoteHub(Port.A, max_packet_size=16)
        p.add_command("ping", to_hub_fmt="repr")
        segundo = s
        break
    except OSError:
        wait(1000)

if p is None:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    wait(3000)
    raise OSError("Sin LMS en Port.A")

# Conectado: carita 3 segundos
hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(3000)

p.call("ping")
hub.display.number(1)

# Mantener viva: parpadeo verde + numero 1
while True:
    hub.light.on(Color.GREEN)
    p.call("ping")
    hub.display.number(1)
    wait(800)
    hub.light.off()
    wait(200)
