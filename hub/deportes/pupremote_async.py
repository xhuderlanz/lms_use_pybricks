# pupremote_async.py (Versión Definitiva v3 - CON add_channel)
import ustruct as struct
from pybricks.iodevices import PUPDevice
from pybricks.parameters import Port
from micropython import const

pr = None
MAX_PKT=const(16); NAME=const(0); SIZE=const(1); TO_HUB_FORMAT=const(2)
# --- Definiciones de tipo de comando de la librería original ---
CALLBACK = const(0)
CHANNEL = const(1)

def connect(port):
    global pr
    pyport = None
    if isinstance(port, Port): pyport = port
    elif isinstance(port, str): pyport = getattr(Port, port)
    else: raise TypeError("Puerto inválido")
    pr = PUPRemoteHub(pyport)

async def call(command_name):
    return await pr.call(command_name)

# Esta función registra un 'Comando' RPC (que usa eval() en la cámara)
def add_command(name, to_hub, from_hub):
    pr.add_command(name, to_hub_fmt=to_hub, from_hub_fmt=from_hub, command_type=CALLBACK)

# --- ¡NUEVA FUNCIÓN AÑADIDA! ---
# Esta función registra un 'Canal' (que usa update_channel() en la cámara)
def add_channel(name, to_hub):
    pr.add_command(name, to_hub_fmt=to_hub, from_hub_fmt="", command_type=CHANNEL)

class PUPRemote:
    def __init__(self, max_packet_size=MAX_PKT):
        self.commands, self.modes = [], {}
    # Esta función ahora acepta 'command_type' para distinguir
    def add_command(self, mode_name: str, to_hub_fmt: str = "", from_hub_fmt: str = "", command_type=CALLBACK):
        msg_size = struct.calcsize(to_hub_fmt)
        self.commands.append({NAME: mode_name, TO_HUB_FORMAT: to_hub_fmt, SIZE: msg_size})
        # Añade 'from_hub_fmt' solo si es un CALLBACK (RPC), no un CHANNEL
        if command_type == CALLBACK:
             self.commands[-1][FROM_HUB_FORMAT] = from_hub_fmt
        self.modes[mode_name] = len(self.commands) - 1
    def decode(self, fmt: str, data: bytes):
        return struct.unpack(fmt, data[:struct.calcsize(fmt)])

class PUPRemoteHub(PUPRemote):
    def __init__(self, port, max_packet_size=MAX_PKT):
        super().__init__(max_packet_size)
        self.pup_device = PUPDevice(port)
    def add_command(self, mode_name, to_hub_fmt = "", from_hub_fmt = "", command_type=CALLBACK):
        # Pasamos el command_type a la función base
        super().add_command(mode_name, to_hub_fmt, from_hub_fmt, command_type)
        modes, n = self.pup_device.info()['modes'], len(self.commands)-1
        assert mode_name == modes[n][0].rstrip('\x00'), f"Discrepancia de nombres: Hub espera '{mode_name}', Camara anuncia '{modes[n][0].rstrip('\x00')}'"
        assert self.commands[-1][SIZE] == modes[n][1], "Discrepancia de tamaño"

    async def call(self, mode_name: str):
        mode = self.modes[mode_name]
        data = await self.pup_device.read(mode)
        raw_data = struct.pack('%db' % len(data), *data)
        result = self.decode(self.commands[mode][TO_HUB_FORMAT], raw_data)
        return result