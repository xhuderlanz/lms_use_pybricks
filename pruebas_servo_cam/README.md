# Prueba servo + cámara (diagnóstico)

Programa de **diagnóstico** para validar dos cosas, todo por el **Port A** del hub (un solo puerto):

1. Mover el servo a un ángulo objetivo (0–180°).
2. Leer datos de visión `(zona, naranja, morado)` con la misma interfaz que `vision_remote.py`.

**No** incluye navegación, disparo ni lógica de `Rampa_con_camara`. Es solo prueba modular.

> **Arquitectura de esta prueba (importante):** la OpenMV está conectada **únicamente a la LMS**, nunca directo al hub. El hub solo habla con la LMS (Port A). La LMS hace de puente: le pregunta a la OpenMV por UART (SerialTalk) y le pasa el resultado al hub por PUPRemote.
>
> ```text
> OpenMV --UART/SerialTalk--> LMS-ESP32 --PUPRemote (Port A)--> Hub
> ```
>
> Esto es distinto del patrón de `hub/deportes/vision_remote.py` (que conecta la OpenMV directo al hub por Port F). **Esa ruta no se usa en esta carpeta.**
>
> El puente OpenMV↔LMS ya está **implementado** con SerialTalk (ver §2 y §6), pero **no se ha probado con hardware real** en esta sesión (no había una OpenMV conectada). Antes de confiar en él, verifica los puntos marcados como "a confirmar en campo".

---

## 1. Qué hay en esta carpeta

```text
pruebas_servo_cam/
├── README.md                      ← esta guía
├── lms/
│   └── main_test_servo_cam.py     ← firmware de la LMS (subir como main.py)
└── hub/
    ├── lms_io.py                  ← módulo reutilizable (servo + visión)
    └── test_servo_cam.py          ← programa de prueba para el hub
```

Script de subida (en la raíz del repo):

```bash
./scripts/subir_test_servo_cam.sh
```

---

## 2. GPIOs del header (tu placa LMS-ESP32 v2)

Fuente teórica: [LMS-ESP32-v2.0 Pinout](https://www.antonsmindstorms.com/docs/lms-esp32-v2-pinout/).  
Tutoriales Anton usan **GPIO 21** para servo ([Geekservo](https://www.antonsmindstorms.com/2025/06/17/advanced-geekservo-usage/)).

La placa es **3,3 V en los GPIO**. No conectes 5 V a un pin de datos.

### Pines a los que SÍ puedes cablear (header físico)

Confirmados en tu placa:

`13, 15, 14, 12, 26, 27, 32, 33, 0, 2, 20, 19, 22, 21`

> **GPIO 18** aparece en el pinout teórico como *Safe*, pero **no está en el header** de tu placa. No lo uses.

### Pines que usamos en esta prueba

| Uso | GPIO | ¿Por qué? |
|-----|------|-----------|
| Servo (señal) | **21** | En el header; ejemplo oficial Anton |
| OpenMV UART TX (LMS → OpenMV) | **33** | En el header; *Safe*; libre de TCS3200 |
| OpenMV UART RX (LMS ← OpenMV) | **19** | En el header; *Safe* |
| Alimentación servo / OpenMV | **5V + GND** | Header de la LMS (5 V desde el hub) |

La OpenMV se conecta **solo** a estos dos pines UART de la LMS. **No** se conecta al hub (ni Port F ni ningún otro).

Constantes en el firmware: `SERVO_GPIO`, `OPENMV_UART_TX`, `OPENMV_UART_RX` en `lms/main_test_servo_cam.py`.

### Cómo priorizar el resto del header

| GPIO | Recomendación |
|------|----------------|
| **19, 20, 21, 22, 33** | Preferidos (*Safe* / accesibles) |
| **26, 27, 32** | *Safe*; en este repo los usa el TCS3200 |
| **13, 14** | Usables (también van al conector display) |
| **0, 2, 12, 15** | Strapping — mejor evitar salvo que sepas el riesgo |

### GPIOs que NO debes usar

| GPIO | Motivo |
|------|--------|
| **18** | No expuesto en el header de tu placa |
| **1, 3** | UART0 USB (boot / REPL) |
| **7, 8** | UART al hub LEGO — **crítico, no tocar** |
| **9, 10, 16, 17** | No expuestos |
| **25** | NeoPixel onboard |

En el resto del repo, el TCS3200 usa **20, 22, 26, 27, 32** y deja **21** (servo) + **19/33** (UART OpenMV) libres.

### ⚠️ Periféricos UART del ESP32 (no solo GPIOs)

`pupremote`/`lpf2` abre internamente `machine.UART(2, tx=7, rx=8, ...)` para hablar
con el hub. Eso significa que el **número de periférico 2 está reservado**,
sin importar qué GPIOs uses para tu propio UART. Si el firmware de la LMS
también crea `UART(2, tx=33, rx=19)` para la cámara, ambos códigos piden el
mismo periférico físico: quien se inicialice último "gana" el mapeo de pines
y deja al otro escribiendo/leyendo por los pines equivocados sin lanzar
ningún error (fue exactamente la causa de los `(0,0,0)` falsos y de la LMS
"apagándose" en la prueba real, ver tabla de §12). Por eso `main_test_servo_cam.py`
usa **`UART(1)`** para la cámara — es el único periférico serie libre en la
LMS-ESP32 v2.

---

## 3. Diagrama de conexiones (esta prueba)

La OpenMV **no** se conecta al hub. Solo hay un cable LEGO (hub↔LMS) y un UART (LMS↔OpenMV).

```text
                    ┌─────────────────────────────┐
                    │     SPIKE PRIME HUB         │
                    │                             │
                    │  Port A ── cable 6 pines ───┼──► LMS-ESP32
                    └─────────────────────────────┘
                                                   │
                         ┌─────────────────────────┴─────────────────────────┐
                         │                    LMS-ESP32 v2                    │
                         │                                                    │
                         │  GPIO 21 ──► señal SERVO                          │
                         │  5V      ──► rojo SERVO                           │
                         │  GND     ──► marrón/negro SERVO                   │
                         │                                                    │
                         │  GPIO 33 TX ──► OpenMV P5 (RX)                    │
                         │  GPIO 19 RX ◄── OpenMV P4 (TX)   SerialTalk       │
                         │  GND / 5V   ──► OpenMV GND / VIN (opcional)       │
                         └────────────────────────────────────────────────────┘
                                                   │
                                          ┌────────┴─────────┐
                                          │      OpenMV       │
                                          │  deteccion intacta│
                                          │  (blobs/thresh)   │
                                          │  SerialTalk        │
                                          │  comando 'get_all' │
                                          └────────────────────┘
```

### Cableado hub ↔ LMS ↔ servo

| Origen | Destino | Nota |
|--------|---------|------|
| Hub **Port A** | Conector 2×3 de la LMS | Cable LEGO 6 pines |
| Servo **GND** (marrón/negro) | **GND** de la LMS | Común |
| Servo **+5V** (rojo) | **5V** de la LMS | Alimentación desde el hub vía LMS |
| Servo **señal** (naranja/amarillo) | **GPIO 21** | PWM — pin del header |

### Cableado LMS ↔ OpenMV (UART, SerialTalk)

| OpenMV | LMS-ESP32 |
|--------|-----------|
| P4 (TX) | GPIO **19** (RX) |
| P5 (RX) | GPIO **33** (TX) — no uses 18, no está en el header |
| GND | GND |
| VIN / 5V (opcional) | 5V de la LMS |

La OpenMV **solo** habla con la LMS por estos 4 cables. No hay ningún cable ni PUPRemote entre la OpenMV y el hub.

---

## 4. Subir el firmware

### 4.1 OpenMV

Abre `openmv/deportes/detección_rampa_v3 1.py` en la IDE de OpenMV y ejecútalo/guárdalo como `main.py` en la cámara. La detección (blobs, thresholds, secciones, score) **no cambió**; lo único añadido es el bloque `SerialTalk` que expone `get_all()` por UART (P4/P5) — ver comentarios `# ===== CAPA DE COMUNICACION =====` en ese archivo.

Requiere la librería `serialtalk` instalada en la OpenMV (igual que en la LMS, ver aviso más abajo). Con la OpenMV conectada por USB, prueba primero:

```bash
~/.local/bin/mpremote connect /dev/ttyACMx mip install github:antonvh/SerialTalk
```

Si tu OpenMV no acepta `mip` (según el puerto/firmware puede variar), usa el Package Manager de [viperIDE.org](https://viperide.org) o copia manualmente la carpeta `serialtalk/` desde [github.com/antonvh/SerialTalk](https://github.com/antonvh/SerialTalk) al almacenamiento de la cámara con la IDE de OpenMV.

### 4.2 LMS

1. Conecta la LMS al PC por USB (`/dev/ttyUSB0` típico).
2. Desconecta el hub del Port A de la LMS (o no ejecutes aún el programa del hub).
3. Desde la raíz del repo:

```bash
./scripts/subir_test_servo_cam.sh
# o con puerto explícito:
./scripts/subir_test_servo_cam.sh /dev/ttyUSB0
```

4. Pulsa **RESET** en la LMS (el script también puede reiniciar; un RESET físico es más seguro).

Modos que quedan activos en la LMS:

| Modo | Nombre | Formato | Qué hace |
|------|--------|---------|----------|
| 0 | `ping` | `repr` | Comprueba enlace |
| 1 | `servo` | `B` (0–255) | Ángulo 0–180° |
| 2 | `cam` | `BBB` | Pide `get_all` a la OpenMV por SerialTalk y devuelve zona, naranja, morado |

> Con `power=True`, PUPRemote limita el nombre del modo a **≤ 5 caracteres**. Por eso se usa `cam` y no `vision`. En el hub, `get_vision_data()` sigue siendo el nombre de la función Python.

> **No uses** `hub/lms_connect.py` con este firmware. Ese módulo espera `ping \| servo \| rgb \| color`. Aquí debes usar `lms_io.py` + `test_servo_cam.py`.

> Sin USB, la LMS **solo enciende** cuando el hub ejecuta un programa PUPRemote que conecte bien. Solo cablear el Port A no alimenta la placa.

> **Confirmado con hardware real:** `serialtalk` NO viene incluida de fábrica en este firmware (a diferencia de `pupremote` y `servo`) — al subir este código por primera vez da `ImportError: no module named 'serialtalk'`. Se soluciona instalándola una vez, por USB:
>
> ```bash
> ~/.local/bin/mpremote connect /dev/ttyUSB0 mip install github:antonvh/SerialTalk
> ```
>
> Esto la copia a `/lib/serialtalk/` en la LMS (usa la red de tu PC, no la de la LMS). Se hace **una sola vez**; sobrevive a futuros `main.py` que subas. Ya se probó: tras instalarla, el firmware arranca con `servo` + `pupremote` + `serialtalk` juntos sin conflicto de GPIO/UART.
>
> El firmware sigue blindado por si en otra placa faltara la librería: si el import o la creación del UART fallan, lo avisa por consola al arrancar, pero `ping` y `servo` siguen funcionando — `cam()` simplemente devuelve `(0,0,0)`.

> Si la OpenMV **no** está conectada/encendida (pero `serialtalk` sí está disponible), `cam()` tampoco rompe el enlace con el hub: imprime el error por consola de la LMS (verificado con hardware real: `('err', '< delimiter not found')`) y devuelve la última lectura buena conocida (o `(0,0,0)` si aún no hubo ninguna).

---

## 5. Preparar el hub (Pybricks)

En el proyecto Pybricks del hub debes tener **juntos** estos archivos:

1. `pupremote_hub.py` — el mismo que ya usas en el resto del proyecto.
2. `lms_io.py` — copia de `pruebas_servo_cam/hub/lms_io.py`.
3. `test_servo_cam.py` — copia de `pruebas_servo_cam/hub/test_servo_cam.py` (**este se ejecuta**).

El hub **no** necesita `vision_remote.py` ni cablear la OpenMV a ningún puerto propio: solo ve la LMS en Port A.

Orden recomendado:

1. Cablea LMS ↔ hub Port A + servo en GPIO 21 + OpenMV en GPIO 33/19 (§3).
2. Sube a la OpenMV el script de detección con SerialTalk activo (§4.1).
3. Puedes desconectar el USB de la LMS (alimentará desde el hub); la OpenMV necesita su propia alimentación (USB o batería).
4. Enciende el hub y ejecuta `test_servo_cam.py`.
5. La matriz cuenta intentos (naranja) mientras arranca; luego carita feliz (verde).

Si no conecta en ~60 s: RESET en la LMS y vuelve a ejecutar el programa del hub.

---

## 6. Qué hace el test al ejecutarse

`test_servo_cam.py` corre **5 tareas en paralelo** (Pybricks `multitask`), diseñadas para que una desconexión accidental (LMS, cámara, o incluso el motor de Port B) **no tumbe el programa**:

1. `tarea_vision()` — lee zona/naranja/morado. Si el enlace no está `OK`, no llama (evita la excepción previsible) y espera a que el watchdog recupere.
2. `tarea_servo()` — mueve el servo según la última zona leída (solo si el ángulo cambia ≥ 2°). Misma lógica de espera que `tarea_vision`.
3. `tarea_motor_b()` — motor en **Port B** oscilando `90° ↔ -90°` en bucle, **ajeno a la LMS**: sigue funcionando aunque la cámara/LMS fallen.
4. `lms_io.watchdog()` — **único** responsable de reconectar (`PUPRemoteHub(...)`) y de mantener viva la comunicación (`process_async()`). Ver §11 para el diseño de tolerancia a fallos.
5. `tarea_salida()` — pulsa **BLUETOOTH** para salir (deja el servo en 0°).

Mapeo trivial de zona → ángulo (no es lógica de misión): zona `0` → `0°`; zona `1..8` → `0..180°`.

La luz del hub refleja el estado del enlace con la LMS (`lms_io.set_on_cambio_estado`): verde = `OK`/`RECUPERADA`, naranja = `TIMEOUT`/`RECONECTANDO`, rojo = `ENODEV`.

---

## 7. API del módulo hub (`lms_io.py`)

Para usar estas funciones en otro programa (p. ej. Rampa más adelante):

```python
import lms_io
from pybricks.parameters import Port
from pybricks.tools import multitask, run_task, wait

lms_io.conectar(Port.A)

async def mi_tarea():
    # SIEMPRE reintenta (no condiciones previas con esta_ok()): en cuanto la
    # llamada vuelva a funcionar, lms_io marca RECUPERADA -> OK por su cuenta.
    try:
        await lms_io.set_servo_angle(90)          # 0–180
        zona, naranja, morado = await lms_io.get_vision_data()
        print(zona, naranja, morado)
    except OSError as e:
        print("LMS caida (%s):" % lms_io.estado(), e)
    await wait(500)

async def main():
    # lms_io.watchdog() mantiene process_async() vivo sobre el MISMO objeto
    # (Pybricks no permite crear PUPRemoteHub de nuevo dentro del multitask);
    # mi_tarea() nunca debe llamar a watchdog() ni recrear el enlace.
    await multitask(lms_io.watchdog(), mi_tarea(), race=True)

run_task(main())
```

| Función | Qué hace |
|---------|----------|
| `conectar(port=Port.A, ...)` | Conexión **inicial** bloqueante, antes de `run_task`; registra `ping`, `servo`, `cam`, `camst`. Único lugar que crea `PUPRemoteHub` |
| `ping()` | Sync: comprueba enlace (lanza `OSError` si la llamada falla) |
| `await set_servo_angle(angle)` | Mueve el servo a `angle` (0–180); valida rango; lanza `OSError` si la llamada falla |
| `await get_vision_data()` | `(zona, naranja, morado)` **reales**; misma firma que `vision_remote`; lanza `OSError` si la llamada falla |
| `await get_vision_status()` | Estado del tramo OpenMV (0/1/2, ver docstring); devuelve `0` en vez de lanzar si la LMS no responde |
| `esta_ok()` | `True` solo si la **última** llamada tuvo éxito (informativo, no bloquea reintentos) |
| `estado()` | Último estado: `"OK"`, `"TIMEOUT"`, `"ENODEV"`, `"RECONECTANDO"`, `"RECUPERADA"` |
| `set_on_cambio_estado(cb)` | `cb(nuevo_estado)` cada vez que cambia — para luces/matriz sin sondear |
| `await watchdog()` | **Tarea 4**: mantiene `process_async()` vivo sobre el mismo objeto creado en `conectar()`; nunca lo recrea. Debe correr siempre en el `multitask`, en paralelo a tus tareas |

---

## 8. Rango y precisión del servo

- El hub y la LMS usan **0–180°** como ángulo **objetivo**.
- `min_pulse=500` / `max_pulse=2500` son un punto de partida típico para un SG90.
- **No se garantiza** que 90° enviados sean exactamente 90° físicos sin calibrar el servo concreto.
- Si el brazo no llega a un extremo, o pasa de más, ajusta `min_pulse` / `max_pulse` en `main_test_servo_cam.py` y vuelve a subir el firmware.

---

## 9. Alimentación

- Con el programa Pybricks en marcha (PUPRemote activo), el hub alimenta la LMS por el Port A.
- El servo toma 5 V del header de la LMS → **misma batería del hub**.
- LED rojo de la LMS encendido = hay 5 V.
- Si el hub se para, la LMS puede quedarse sin alimentación o en mal estado: **RESET** antes de reintentar.

---

## 10. Integración futura con Rampa

Cuando quieras conectar esto a `hub/deportes/Rampa_con_camara_26_de_septiembre.py`:

1. Sustituir `from vision_remote import get_vision_data` por `from lms_io import get_vision_data` (misma firma) y **quitar** el cableado de la OpenMV a Port F (ya no hace falta, va por la LMS).
2. Añadir `lms_io.process()` al `multitask` de `main()`.
3. Usar `await lms_io.set_servo_angle(ang)` para el mecanismo interno.
4. El puente OpenMV↔LMS ya vive dentro de `cam()` en el firmware LMS; si cambia el protocolo de la cámara, solo se toca ese archivo — el hub no cambia.

---

## 11. Diseño de tolerancia a fallos (LMS / cámara / motor B)

Problema original: `lms_io.process()` llamaba a `_p.process_async()` sin capturar
`OSError`. Cuando se desconectaba un cable (p. ej. GND de la cámara, que puede
hacer que la LMS se reinicie o pierda el enlace LPF2), `process_async()` lanzaba
`OSError: [Errno 19] ENODEV`, esa excepción subía sin capturar por el `multitask`
(`race=True` cancela **todo** el grupo si una tarea termina, incluso por
excepción) y el programa completo moría con traceback.

> **⚠️ Restricción dura de Pybricks (confirmada con hardware real, 14-jul-2026):**
> los objetos de dispositivo (`PUPRemoteHub`, `Motor`, sensores…) **solo pueden
> crearse antes de que empiece el multitasking**. La primera versión de este
> fix intentaba "reconectar" llamando a `PUPRemoteHub(...)` de nuevo dentro de
> `watchdog()`, y eso lanzó `RuntimeError: This can only be called before
> multitasking starts.` — Pybricks no permite instanciar dispositivos nuevos
> en caliente. **Diseño corregido:** `_p` se crea **una sola vez** en
> `conectar()` (antes de `run_task`) y **nunca se recrea**. Todo lo demás
> reintenta sobre ese mismo objeto — el firmware Pybricks moderno resincroniza
> el puerto automáticamente cuando el cable físico vuelve, sin que el lado
> Python tenga que hacer nada especial (ver [pybricks/support#43](https://github.com/pybricks/support/issues/43)).
> Si tu firmware es más antiguo y el objeto **no** se recupera solo, la única
> salida es reiniciar el programa Pybricks (limitación de la plataforma, no
> de este código).

**Reglas del diseño actual:**

1. **Un solo objeto, creado una vez.** `_p` se instancia solo en `conectar()`,
   antes del `multitask`. Ninguna función vuelve a llamar `PUPRemoteHub(...)`.
2. **Un solo punto mantiene el enlace vivo.** `lms_io.watchdog()` es la única
   tarea que corre `process_async()` en bucle; si falla, reintenta sobre el
   mismo `_p` con una espera (`RETRY_MS`), nunca lo recrea.
3. **Las tareas de aplicación siempre reintentan, nunca se quedan esperando
   a que "algo más" confirme la recuperación.** `tarea_vision`/`tarea_servo`
   llaman a `get_vision_data`/`set_servo_angle` en cada ciclo sin condición
   previa; en cuanto una llamada vuelve a tener éxito, `lms_io` marca el
   estado `RECUPERADA`→`OK` por su cuenta. Así no hay punto ciego: cualquiera
   de las tareas puede ser la que detecte que el cable volvió.
4. **Detectar y relanzar, no capturar-y-ocultar.** `get_vision_data`,
   `set_servo_angle`, `ping` clasifican el error (`_marcar_fallo`) y **vuelven
   a lanzarlo**; cada tarea decide qué hacer con su propio fallo (loguear,
   esperar), sin un `try/except` gigante que lo tape todo.
5. **Estados explícitos y con nombre**, para que los logs sean inequívocos:
   `OK`, `TIMEOUT` (hubo `OSError` pero no es "sin dispositivo"), `ENODEV`
   (puerto vacío: cable suelto o LMS apagada), `RECONECTANDO` (el watchdog
   sigue reintentando sobre el mismo objeto), `RECUPERADA` (transitorio, pasa
   a `OK` en el siguiente ciclo).
6. **Cada tarea es independiente.** `tarea_motor_b()` no importa nada de
   `lms_io`: aunque el enlace con la LMS esté en `ENODEV`, el motor de Port B
   sigue oscilando. Si el motor B mismo se desconecta, su propio
   `try/except OSError` lo aísla sin afectar a la cámara/servo.
7. **`multitask(..., race=True)` solo lo cancela `tarea_salida()`** (al pulsar
   BLUETOOTH). Ninguna tarea de datos (`tarea_vision`, `tarea_servo`,
   `tarea_motor_b`, `watchdog`) termina nunca por su cuenta: todas son
   `while _activo: ...` con manejo de error interno, así que `race=True` no
   se dispara por un fallo de hardware.

---

## 12. Problemas frecuentes

| Síntoma | Qué hacer |
|---------|-----------|
| Carita triste / `Sin LMS` | RESET LMS, Port A correcto, esperar hasta ~60 s |
| Cable Port A se desconecta a mitad del test (`ENODEV`) y el programa se caía | **Ya corregido (ver §11):** `lms_io.watchdog()` captura el `OSError` y reintenta `process_async()` sobre el **mismo** objeto (Pybricks no permite recrearlo en marcha). `tarea_vision`/`tarea_servo` siguen reintentando cada ciclo y detectan solas la recuperación; `tarea_motor_b` ni se entera. Copia `lms_io.py` y `test_servo_cam.py` actualizados al proyecto Pybricks. |
| `RuntimeError: This can only be called before multitasking starts` | Intentabas crear un `PUPRemoteHub`/`Motor`/sensor **dentro** de una tarea ya corriendo en el `multitask`. Pybricks solo permite crear dispositivos antes de `run_task()`. Crea todos los objetos de dispositivo al principio del script (como `motor_b = Motor(Port.B)` y `lms_io.conectar(...)` en `test_servo_cam.py`) y nunca dentro de una tarea `async`. |
| `AssertionError` de modos / nombre | El hub y la LMS no coinciden; usa `lms_io.py` (modos `ping\|servo\|cam`), **no** `lms_connect.py`. También: nombres ≤ 5 chars con `power=True`. |
| LMS no enciende (LED rojo apagado) | 1) ¿Hay USB o programa del hub corriendo? Sin uno de los dos no hay 5 V. 2) RESET LMS. 3) Sube de nuevo este firmware. 4) Ejecuta `test_servo_cam.py` (no `lms_connect`). |
| Servo no se mueve | GND / 5 V / GPIO 21; confirmar LED rojo LMS; revisar que el firmware sea el de esta carpeta |
| Ángulos “raros” | Calibrar `min_pulse`/`max_pulse`; el rango es nominal 0–180 |
| Visión siempre en `(0,0,0)` **y la LMS se apaga/deja de responder** al usar `cam()` | **Causa raíz confirmada con hardware real (14-jul-2026):** el firmware anterior abría el UART de la cámara con `machine.UART(2, tx=33, rx=19)`, pero `pupremote`/`lpf2` ya usa internamente `UART(2, tx=7, rx=8)` para el hub — mismo periférico físico, dos configuraciones peleando por él. Quien se crea último (`PUPRemoteSensor`, después en el archivo) se queda con los pines, y `_cam_uart` termina leyendo/escribiendo por error en la línea del hub: nunca llegan datos de la OpenMV (de ahí el `(0,0,0)`) y se corrompe el propio protocolo LPF2 (de ahí que la LMS se "apague"). **Ya corregido:** la cámara usa `UART(1)` (ver §2, "Periféricos UART del ESP32"). Si vuelve a pasar, comprueba en el firmware que `OPENMV_UART_ID = 1` y NO `2`. |
| Quiero saber si `(0,0,0)` es un dato real o "no hay enlace" | Usa `await lms_io.get_vision_status()` (comando `camst`): `0` = la OpenMV nunca respondió, `1` = enlace OK ahora, `2` = enlace caído pero ya funcionó antes. `test_servo_cam.py` ya lo imprime junto a cada lectura. |
| `ImportError: no module named 'serialtalk'` (LMS u OpenMV) | Instala la librería una vez por USB: `mpremote connect /dev/ttyUSBx mip install github:antonvh/SerialTalk` (verificado: funciona en la LMS sin tocar nada más) |
| `cam(): SIN RESPUESTA de OpenMV: ...` en consola de la LMS | Revisa baudrate (`OPENMV_BAUDRATE`), cableado TX↔RX cruzado, que la OpenMV esté encendida y corriendo el script, y que sea realmente un timeout (bytes que nunca llegan) y no una respuesta inválida (`cam(): respuesta INVALIDA...`, que indica que sí llegan bytes pero mal interpretados) |

---

## 13. Pendiente (no cubierto por esta prueba)

Ya verificado con hardware real (14-jul-2026):

- `serialtalk` instalada y funcionando en la LMS y en la OpenMV.
- El firmware de la LMS arranca sin conflicto (`servo` + `pupremote` + `serialtalk` juntos).
- **Causa raíz de `(0,0,0)` falso + apagado de la LMS encontrada y corregida:** colisión de periférico `UART(2)` entre el enlace al hub (`pupremote`/`lpf2`) y el enlace a la cámara. Confirmado por introspección directa (`p.lpup.UART_N == 2`, `tx=7`, `rx=8`) y corregido moviendo la cámara a `UART(1)`. Ver tabla de §12.
- Se agregó el comando `camst` (estado del enlace OpenMV) para no confundir un `(0,0,0)` real con "no hay datos".
- Se agregó en la OpenMV (`deteccion_rampa_v5.py`) un contador opcional de llamadas a `get_all()` — **solo depuración de comunicación, no toca la detección** — para confirmar visualmente en el IDE que las peticiones de la LMS sí están llegando.
- **Tolerancia a fallos de cable (desconexión accidental):** rediseño completo de `lms_io.py` con máquina de estados (`OK`/`TIMEOUT`/`ENODEV`/`RECONECTANDO`/`RECUPERADA`) y un único punto de reconexión (`watchdog()`). Se agregó una tarea de motor en Port B, totalmente ajena a la LMS, para demostrar que una tarea sin relación con la cámara sigue viva aunque el enlace caiga. Ver §11.

**Verificado end-to-end con hardware real (14-jul-2026, IDE de OpenMV cerrado):**

- Se encontró que el `main.py` guardado en el filesystem de la OpenMV estaba **truncado** (cortaba a mitad de una función, sin el bloque `SerialTalk` ni el bucle de detección). Esto pasó inadvertido porque el IDE ejecuta el buffer del editor por USB al darle Play, sin depender de lo que haya guardado en el flash — así que las pruebas anteriores "funcionaban" en la OpenMV solo mientras el IDE estaba abierto. Se resubió `deteccion_rampa_v5.py` completo como `main.py`; ahora la OpenMV arranca sola (sin IDE) y publica valores correctamente.
- Con ambas placas en su `main.py` normal (sin hub ni IDE), se llamó a `st.call('get_all')` directamente por `UART(1)` desde la LMS y se obtuvieron **6/6 respuestas válidas con datos reales y variables**: `('get_allack', (6, 16, 1))`, `('get_allack', (3, 19, 0))`, etc. Esto confirma que el enlace físico LMS↔OpenMV (UART1 ↔ UART3, GPIO 33/19 ↔ P4/P5) funciona correctamente tras el fix de la colisión de `UART(2)`.

Falta (con el hub):

- Ejecutar `test_servo_cam.py` en el hub y confirmar que `camst()` devuelve `1` y los valores de zona/naranja/morado coinciden con los `VALORES PUBLICADOS` que imprime la OpenMV.
- Si tras el fix aún hay timeouts esporádicos (no colisión, sino que la OpenMV tarda en llegar a `st.process_uart()` a mitad de un frame), se puede subir `OPENMV_CALL_TIMEOUT_MS` un poco más (ya está en 300 ms, con margen hasta el heartbeat de 1000 ms del hub).
- Calibración fina del servo para precisión física exacta.
- Integración real dentro de `Rampa_con_camara` (solo se deja la API lista).
