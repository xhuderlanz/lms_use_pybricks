# Conexion PUPRemote a la LMS — orden de modos compartido
#
# Debe coincidir con lms/main_unificado.py:
#   0=ping  1=servo  2=rgb  3=color
#
# Uso en proyecto Pybricks (copiar junto a pupremote_hub.py):
#   from lms_connect import conectar_lms
#   lms = conectar_lms(Port.A, hasta="servo")   # solo ping+servo
#   lms = conectar_lms(Port.A, hasta="rgb")     # calibracion
#   lms = conectar_lms(Port.A)                  # todos (default)

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port
from pybricks.tools import wait

MODOS = ("ping", "servo", "rgb", "color")


def registrar_modos(p, hasta="color"):
  """Registra modos en orden sin saltar ninguno."""
  p.add_command("ping", to_hub_fmt="repr")
  if hasta == "ping":
    return p

  p.add_command("servo", to_hub_fmt="b", from_hub_fmt="b")
  if hasta == "servo":
    return p

  p.add_command("rgb", to_hub_fmt="HHH")
  if hasta == "rgb":
    return p

  p.add_command("color", to_hub_fmt="b")
  return p


def conectar_lms(port=Port.A, hasta="color", max_intentos=60, on_intento=None):
  """
  Conecta al Port.A y registra modos hasta el indicado.
  hasta: "ping" | "servo" | "rgb" | "color"
  """
  if hasta not in MODOS:
    raise ValueError("hasta debe ser: " + ", ".join(MODOS))

  ultimo_error = None
  for intento in range(1, max_intentos + 1):
    if on_intento:
      on_intento(intento)
    try:
      p = PUPRemoteHub(port, max_packet_size=16)
      registrar_modos(p, hasta)
      return p
    except (OSError, AssertionError) as e:
      ultimo_error = e
      print("Intento", intento, ":", e)
      wait(1000)

  raise OSError("Sin LMS en", port, ":", ultimo_error)
