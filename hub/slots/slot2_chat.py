# slot2_chat.py — Slot 2: interactuar con la LMS
# ORDEN de comandos debe coincidir con main.py en la LMS:
#   1. ping  2. echo  3. inbox

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port, Button, Color, Icon
from pybricks.hubs import PrimeHub
from pybricks.tools import wait

hub = PrimeHub()
MAX_SEGUNDOS = 60

mensajes = ["hola", "ping", "ok", "bye", "si", "no"]
indice = 0
ultimo_lms = -1
bt_antes = False

hub.light.on(Color.ORANGE)
hub.display.number(0)
p = None

for s in range(1, MAX_SEGUNDOS + 1):
    hub.display.number(s)
    hub.light.on(Color.ORANGE)
    try:
        p = PUPRemoteHub(Port.A, max_packet_size=16)
        p.add_command("ping", to_hub_fmt="repr")
        p.add_command("echo", from_hub_fmt="b", to_hub_fmt="b")
        p.add_channel("inbox", to_hub_fmt="b")
        break
    except OSError:
        wait(1000)

if p is None:
    hub.display.icon(Icon.SAD)
    hub.light.on(Color.RED)
    wait(3000)
    raise OSError("Sin LMS en Port.A")

hub.display.icon(Icon.HAPPY)
hub.light.on(Color.GREEN)
wait(2000)
p.call("ping")
hub.display.char(mensajes[indice][0].upper())

while True:
    try:
        codigo = p.call("inbox")
        if codigo != ultimo_lms and codigo is not None and 32 <= codigo < 127:
            ultimo_lms = codigo
            hub.display.char(chr(codigo).upper())
            hub.light.blink(Color.CYAN, [100, 100])
    except:
        pass

    botones = hub.buttons.pressed()

    if Button.LEFT in botones:
        indice = (indice - 1) % len(mensajes)
        hub.display.char(mensajes[indice][0].upper())
        wait(300)

    if Button.RIGHT in botones:
        indice = (indice + 1) % len(mensajes)
        hub.display.char(mensajes[indice][0].upper())
        wait(300)

    bt_ahora = Button.BLUETOOTH in botones
    if bt_ahora and not bt_antes:
        try:
            resp = p.call("echo", indice)
            hub.display.char(mensajes[resp][0].upper() if 0 <= resp < len(mensajes) else "?")
            hub.light.blink(Color.GREEN, [150, 150])
        except:
            hub.light.blink(Color.RED, [150, 150])
        wait(400)

    bt_antes = bt_ahora
    wait(50)
