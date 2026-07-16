# vision_remote.py — PUPRemote estándar (pupremote_hub con multitask)
from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port
from pybricks.tools import wait

print("Estableciendo conexión...")
p = PUPRemoteHub(Port.F, max_packet_size=16)
print("Esperando sincronización con el sensor...")
wait(500)

print("Registrando CANAL 'get_all'...")
p.add_channel('get_all', to_hub_fmt='BBB')
print("✅ Conexión y canal listos.")


async def get_vision_data():
    """Lee (sección_prioritaria, total_naranja, total_morado) desde OpenMV."""
    return await p.call_multitask('get_all')


async def process_remote():
    """Ejecutar en multitask antes de usar get_vision_data()."""
    await p.process_async()
