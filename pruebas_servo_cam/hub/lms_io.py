# lms_io.py — modulo de conexion TOLERANTE A FALLOS con la LMS (hub Pybricks)
# Conexion a la LMS (Port A) para:
#   - control de servo por angulo objetivo (0-180)
#   - lectura de datos de vision (zona, naranja, morado)
#
# Interfaz compatible con vision_remote.py: get_vision_data() -> (zona, org, mag)
# Requiere pupremote_hub.py en el proyecto.
# LMS: pruebas_servo_cam/lms/main_test_servo_cam.py  (orden: ping, servo, cam, camst)
#
# RESTRICCION DURA DE PYBRICKS (confirmada con hardware real, 14-jul-2026):
#   Los objetos de dispositivo (PUPRemoteHub, Motor, sensores...) SOLO pueden
#   crearse ANTES de que empiece el multitasking (antes de run_task/multitask).
#   Intentar volver a crear PUPRemoteHub(...) dentro de una tarea en marcha
#   lanza: RuntimeError: This can only be called before multitasking starts.
#   -> NO se puede "reconectar" creando un objeto nuevo en caliente.
#
# DISEÑO DE ROBUSTEZ (ver README §11 para el analisis completo):
#   - _p se crea UNA sola vez en conectar(), antes de run_task(). Nunca se
#     vuelve a instanciar. Todo lo que sigue reintenta sobre ESE MISMO objeto.
#   - El firmware Pybricks moderno resincroniza el puerto solo cuando el
#     cable vuelve (confirmado: pybricks/support#43). Por eso basta con
#     seguir llamando process_async()/call_multitask() sobre el mismo _p:
#     cuando el cable regresa, las llamadas empiezan a funcionar de nuevo
#     SIN recrear nada.
#   - Un solo punto reintenta el "keepalive": watchdog(). Las demas funciones
#     NUNCA reconectan, solo detectan el fallo, marcan el estado y vuelven a
#     lanzar la excepcion para que la tarea que llamo decida que hacer.
#   - Estados explicitos de depuracion (exactamente estos 5, ver requisitos):
#       OK            -> ultima llamada real funciono
#       TIMEOUT       -> OSError que NO es "dispositivo ausente" (enlace lento/inestable)
#       ENODEV        -> el puerto no tiene nada conectado (cable suelto, LMS apagada)
#       RECONECTANDO  -> watchdog() sigue reintentando sobre el mismo objeto
#       RECUPERADA    -> una llamada acaba de volver a funcionar (transitorio, pasa a OK)
#
# Cableado en la LMS (pines del HEADER fisico):
#   Servo senal = GPIO 21
#   OpenMV UART = GPIO 33 TX / 19 RX  (GPIO 18 NO esta en el header)
#   https://www.antonsmindstorms.com/docs/lms-esp32-v2-pinout/

from pupremote_hub import PUPRemoteHub
from pybricks.parameters import Port
from pybricks.tools import wait

SERVO_MIN = 0
SERVO_MAX = 180
RETRY_MS = 500
ENODEV = 19  # errno.ENODEV. Se hardcodea: 'errno' no esta garantizado en Pybricks.

# --- Estados de depuracion (strings, exactamente los pedidos) ---
EST_OK = "OK"
EST_TIMEOUT = "TIMEOUT"
EST_ENODEV = "ENODEV"
EST_RECONECTANDO = "RECONECTANDO"
EST_RECUPERADA = "RECUPERADA"

_p = None                  # se crea UNA vez en conectar(); nunca se recrea
_estado = EST_RECONECTANDO  # hasta que conectar() tenga exito
_on_cambio_estado = None    # callback opcional: on_cambio_estado(nuevo_estado)


def _registrar_comandos(p):
    """Orden FIJO — debe coincidir exactamente con el firmware LMS."""
    p.add_command("ping", to_hub_fmt="repr")
    p.add_command("servo", to_hub_fmt="B", from_hub_fmt="B")
    p.add_command("cam", to_hub_fmt="BBB")
    p.add_command("camst", to_hub_fmt="B")


def set_on_cambio_estado(callback):
    """callback(nuevo_estado:str). Util para actualizar luces/matriz del hub
    sin que cada tarea tenga que sondear estado() por su cuenta."""
    global _on_cambio_estado
    _on_cambio_estado = callback


def _set_estado(nuevo):
    global _estado
    if nuevo != _estado:
        print("LMS estado: %s -> %s" % (_estado, nuevo))
        _estado = nuevo
        if _on_cambio_estado:
            _on_cambio_estado(nuevo)


def estado():
    """Ultimo estado conocido del enlace: OK/TIMEOUT/ENODEV/RECONECTANDO/RECUPERADA."""
    return _estado


def esta_ok():
    """True solo si la ULTIMA llamada real (servo/cam/camst/process) funciono."""
    return _estado == EST_OK


def _clasificar(e):
    """ENODEV = puerto sin dispositivo; cualquier otro OSError = TIMEOUT
    (enlace inestable/lento, no necesariamente un cable suelto)."""
    if isinstance(e, OSError) and len(e.args) and e.args[0] == ENODEV:
        return EST_ENODEV
    return EST_TIMEOUT


def _marcar_fallo(e):
    """Reporta el fallo sobre el MISMO _p (nunca se destruye ni se recrea)."""
    _set_estado(_clasificar(e))


def _marcar_ok():
    if _estado != EST_OK:
        _set_estado(EST_RECUPERADA)
    _set_estado(EST_OK)


def conectar(port=Port.A, max_intentos=60, on_intento=None, max_packet_size=16):
    """Conexion INICIAL bloqueante, ANTES de run_task()/multitask.

    Este es el UNICO lugar de todo el modulo donde se llama a
    PUPRemoteHub(...). Pybricks no permite crear dispositivos nuevos una
    vez que el multitasking esta activo (ver cabecera del archivo).

    No uses hub/lms_connect.py con este firmware: espera modos rgb/color
    y formatos distintos. Esta placa solo enciende (sin USB) cuando el hub
    ejecuta un programa PUPRemote que conecte bien.
    """
    global _p
    ultimo = None
    for n in range(1, max_intentos + 1):
        if on_intento:
            on_intento(n)
        try:
            p = PUPRemoteHub(port, max_packet_size=max_packet_size)
            _registrar_comandos(p)
            _p = p
            _set_estado(EST_OK)
            return p
        except (OSError, AssertionError) as e:
            ultimo = e
            print("Intento", n, ":", e)
            wait(1000)
    raise OSError("Sin LMS en Port %s: %s" % (port, ultimo))


def ping():
    if _p is None:
        raise OSError(ENODEV, "LMS nunca conectada: llama a conectar() primero")
    try:
        r = _p.call("ping")
        _marcar_ok()
        return r
    except OSError as e:
        _marcar_fallo(e)
        raise


async def set_servo_angle(angle):
    """Mueve el servo a un angulo objetivo EXACTO (0-180).

    Lanza OSError si la llamada falla: la tarea que llama decide si lo
    ignora, lo loguea o espera. Esta funcion NUNCA recrea el enlace.
    """
    if _p is None:
        raise OSError(ENODEV, "LMS nunca conectada: llama a conectar() primero")
    if angle < SERVO_MIN or angle > SERVO_MAX:
        raise ValueError("angle fuera de rango %d-%d: %r" % (SERVO_MIN, SERVO_MAX, angle))
    try:
        r = await _p.call_multitask("servo", int(round(angle)))
        _marcar_ok()
        return r
    except OSError as e:
        _marcar_fallo(e)
        raise


async def get_vision_data():
    """Lee (zona, naranja, morado). Misma firma que vision_remote.get_vision_data.
    Lanza OSError si la llamada falla (ver set_servo_angle)."""
    if _p is None:
        raise OSError(ENODEV, "LMS nunca conectada: llama a conectar() primero")
    try:
        r = await _p.call_multitask("cam")
        _marcar_ok()
        return r
    except OSError as e:
        _marcar_fallo(e)
        raise


async def get_vision_status():
    """Estado del enlace LMS<->OpenMV (independiente de los datos):
    0 = nunca hubo respuesta valida de la OpenMV
    1 = enlace OK (ultimo get_all funciono)
    2 = enlace caido, pero ya funciono antes
    Si la LMS no responde, devuelve 0 en vez de lanzar excepcion: es
    informativo, no critico, y no debe ensuciar el log de tarea_vision.
    """
    if _p is None:
        return 0
    try:
        r = await _p.call_multitask("camst")
        _marcar_ok()
        return r
    except OSError as e:
        _marcar_fallo(e)
        return 0


async def watchdog():
    """Tarea 4 (supervisor/recuperacion). UNICO lugar que mantiene viva la
    comunicacion de bajo nivel (process_async) sobre el objeto _p creado en
    conectar(). Nunca crea un _p nuevo (Pybricks no lo permite en marcha):
    solo sigue reintentando process_async() hasta que el puerto vuelva.

    Cualquier OSError se clasifica (ENODEV/TIMEOUT) y se reintenta en el
    siguiente ciclo, sin propagar la excepcion hacia arriba.
    """
    if _p is None:
        raise RuntimeError("lms_io.conectar() debe llamarse antes de watchdog()")
    while True:
        try:
            await _p.process_async()
            # process_async no deberia retornar por si sola en operacion
            # normal; si pasa, se trata igual que un fallo transitorio.
            _marcar_fallo(OSError(ENODEV, "process_async termino"))
        except OSError as e:
            _marcar_fallo(e)

        if _estado == EST_OK:
            await wait(20)
            continue

        # Backoff visible: se sabe que esta caido (ENODEV/TIMEOUT) y ahora
        # el watchdog pasa a reintentar activamente sobre el MISMO _p.
        _set_estado(EST_RECONECTANDO)
        await wait(RETRY_MS)
