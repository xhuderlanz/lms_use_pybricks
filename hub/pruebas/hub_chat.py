# hub_chat.py — chat con arranque en frio (sin USB previo en LMS)

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port, Button
from pybricks.hubs import PrimeHub
from pybricks.tools import wait

hub = PrimeHub()
INTENTOS = 120


def conectar_lms(port):
    print("=== Arranque en frio (sin USB en LMS) ===")
    for n in range(INTENTOS):
        try:
            p = PUPRemoteHub(port, max_packet_size=16)
            p.add_command("echo", from_hub_fmt="b", to_hub_fmt="b")
            p.add_channel("inbox", to_hub_fmt="b")
            print("LMS conectada en intento", n + 1)
            return p
        except OSError:
            if (n + 1) % 4 == 0:
                hub.display.char(str((n // 4) % 9 + 1))
                print("Esperando LMS...", n + 1, "/", INTENTOS)
            wait(500)
    raise OSError("No se pudo conectar. Revisa cable LEGO y bateria.")


p = conectar_lms(Port.A)

mensajes = ["hola", "ping", "ok", "bye", "si", "no"]
indice = 0
ultimo_lms = -1
bt_antes = False

print("=== Chat Prime Hub <-> LMS ===")
print("LEFT/RIGHT: elegir | BLUETOOTH: enviar")

while True:
    try:
        codigo = p.call("inbox")
        if codigo != ultimo_lms and codigo is not None and 32 <= codigo < 127:
            ultimo_lms = codigo
            print("[LMS -> Hub]:", chr(codigo))
    except Exception as e:
        print("Error inbox:", e)
        wait(200)

    botones = hub.buttons.pressed()

    if Button.LEFT in botones:
        indice = (indice - 1) % len(mensajes)
        hub.display.char(mensajes[indice][0].upper())
        print("Seleccionado:", mensajes[indice])
        wait(300)

    if Button.RIGHT in botones:
        indice = (indice + 1) % len(mensajes)
        hub.display.char(mensajes[indice][0].upper())
        print("Seleccionado:", mensajes[indice])
        wait(300)

    bt_ahora = Button.BLUETOOTH in botones
    if bt_ahora and not bt_antes:
        try:
            resp = p.call("echo", indice)
            print("[Hub -> LMS]:", mensajes[indice])
            print("[LMS respondio]:", mensajes[resp] if 0 <= resp < len(mensajes) else resp)
        except Exception as e:
            print("Error echo:", e)
        wait(500)

    bt_antes = bt_ahora
    wait(50)
