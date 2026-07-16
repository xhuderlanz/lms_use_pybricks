# hub_ping_led.py — deteccion rapida + feedback en LEDs (sin Bluetooth)

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port, Color, Icon
from pybricks.hubs import PrimeHub
from pybricks.tools import wait

hub = PrimeHub()

# Reintento cada 150 ms (antes 500-1000 ms)
INTERVALO_MS = 150
MAX_INTENTOS = 200   # ~30 s maximo
MOSTRAR_SEG_CADA = 7  # ~1 s entre numeros en pantalla (7 x 150 ms)

hub.light.on(Color.ORANGE)
p = None
segundo = 0

for i in range(MAX_INTENTOS):
    if i % MOSTRAR_SEG_CADA == 0:
        hub.display.number(i // MOSTRAR_SEG_CADA + 1)
    try:
        p = PUPRemoteHub(Port.A, max_packet_size=16)
        p.add_command("ping", to_hub_fmt="repr")
        segundo = i // MOSTRAR_SEG_CADA + 1
        break
    except OSError:
        wait(INTERVALO_MS)

if p is None:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    raise OSError("Sin sensor en Port.A")

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(300)

p.call("ping")
hub.display.char("P")
wait(200)

while True:
    hub.light.on(Color.GREEN)
    p.call("ping")
    hub.display.number(segundo)
    wait(700)
    hub.light.off()
    wait(100)
