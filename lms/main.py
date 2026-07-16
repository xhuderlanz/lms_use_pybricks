# main.py — modo autónomo (sin PC)
# Arranca solo al encender la LMS-ESP32.
# El hub debe estar ejecutando hub_chat.py para mantener 5V (heartbeat PUPRemote).

from pupremote import PUPRemoteSensor

mensajes = ["hola", "ping", "ok", "bye", "si", "no"]
mensaje_para_hub = 255


def echo(indice):
    if 0 <= indice < len(mensajes):
        print("[HUB -> LMS]:", mensajes[indice])
        return indice
    print("[HUB -> LMS]: indice", indice)
    return 99


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("echo", from_hub_fmt="b", to_hub_fmt="b")
p.add_channel("inbox", to_hub_fmt="b")

print("=== Chat LMS autonomo listo ===")

while True:
    if mensaje_para_hub != 255:
        p.update_channel("inbox", mensaje_para_hub)
        mensaje_para_hub = 255
    p.process()
