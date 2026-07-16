# main.py — compatible con slot1 (ping) y slot2 (chat)
from pupremote import PUPRemoteSensor

mensajes = ["hola", "ping", "ok", "bye", "si", "no"]
mensaje_para_hub = 255


def ping():
    return "pong"


def echo(indice):
    if 0 <= indice < len(mensajes):
        return indice
    return 99


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("ping", to_hub_fmt="repr")
p.add_command("echo", from_hub_fmt="b", to_hub_fmt="b")
p.add_channel("inbox", to_hub_fmt="b")

while True:
    if mensaje_para_hub != 255:
        p.update_channel("inbox", mensaje_para_hub)
        mensaje_para_hub = 255
    p.process()
