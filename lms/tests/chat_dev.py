# chat_dev.py — desarrollo con PC conectada por USB
# Ejecutar con: mpremote connect /dev/ttyUSB0 run lms/tests/chat_dev.py
# NO usar como main.py (el hilo de terminal bloquea el REPL si se guarda como main).

from pupremote import PUPRemoteSensor
import _thread

mensajes = ["hola", "ping", "ok", "bye", "si", "no"]
mensaje_para_hub = 255


def echo(indice):
    if 0 <= indice < len(mensajes):
        texto = mensajes[indice]
        print("\n[HUB -> LMS]:", texto)
        return indice
    print("\n[HUB -> LMS]: indice", indice)
    return 99


def leer_terminal():
    global mensaje_para_hub
    while True:
        try:
            linea = input().strip()
            if linea:
                mensaje_para_hub = ord(linea[0])
                print("[LMS -> Hub]:", linea[0])
        except:
            pass


p = PUPRemoteSensor(power=True, max_packet_size=16)
p.add_command("echo", from_hub_fmt="b", to_hub_fmt="b")
p.add_channel("inbox", to_hub_fmt="b")

_thread.start_new_thread(leer_terminal, ())

print("=== Chat LMS (modo dev) ===")
print("Escribe 1 letra + Enter para enviar al hub")

while True:
    if mensaje_para_hub != 255:
        p.update_channel("inbox", mensaje_para_hub)
        mensaje_para_hub = 255
    p.process()
