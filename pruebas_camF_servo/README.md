# Cámara Port F + LMS solo servo

Arquitectura con la OpenMV **directo al hub** (Port F, como en `hub/deportes/vision_remote.py`) y la LMS-ESP32 dedicada **únicamente al servo** (Port A), más un motor LEGO oscilando en Port B. Todo tolerante a desconexiones de cable en caliente.

> **Por qué esta carpeta existe:** en `pruebas_servo_cam/` la OpenMV, la LMS y el servo compartían el mismo Port A. Al arrancar el `multitask`, la suma de corrientes (OpenMV ~230 mA + servo con picos ~700–900 mA + LMS) superaba lo que ese puerto puede entregar de forma estable y el hub le cortaba la energía a la LMS (brownout). La solución aquí es **repartir la carga en tres puertos distintos** en vez de optimizar software sobre un solo puerto saturado. No se modifica nada de `pruebas_servo_cam/` (queda como experimento con UART LMS↔OpenMV).

```text
OpenMV  --PUPRemote-->  Hub Port F   (visión; OpenMV alimentada por ese puerto)
LMS     --PUPRemote-->  Hub Port A   (solo servo)
Motor LEGO             --> Hub Port B (oscila 90 ↔ -90)
```

---

## 1. Qué hay en esta carpeta

```text
pruebas_camF_servo/
├── README.md                          ← esta guía
├── openmv/
│   └── deteccion_rampa_portF.py       ← firmware OpenMV (subir como main.py)
├── lms/
│   └── main_servo_only.py             ← firmware LMS: solo ping+servo (subir como main.py)
├── hub/
│   ├── vision_io.py                   ← módulo Port F (cámara), tolerante a fallos
│   ├── lms_io.py                      ← módulo Port A (servo), tolerante a fallos
│   └── test_continuo.py               ← programa de prueba para el hub (este se ejecuta)
└── scripts/
    └── subir_lms.sh                   ← sube main_servo_only.py a la LMS por USB
```

---

## 2. Diagrama de cableado

```text
                    ┌───────────────────────────────────────────┐
                    │              SPIKE PRIME HUB               │
                    │                                             │
                    │  Port F ──cable 6 pines──►  OpenMV           │
                    │  Port A ──cable 6 pines──►  LMS-ESP32        │
                    │  Port B ──cable 6 pines──►  Motor LEGO       │
                    └───────────────────────────────────────────┘
                          │                    │
              ┌───────────┘                    └───────────────┐
              ▼                                                 ▼
     ┌──────────────────┐                          ┌─────────────────────────┐
     │      OpenMV       │                          │        LMS-ESP32 v2      │
     │  detección intacta│                          │                           │
     │  (blobs/thresh)   │                          │  GPIO 21 ──► señal SERVO │
     │  PUPRemoteSensor  │                          │  5V      ──► rojo SERVO  │
     │  canal 'cam'      │                          │  GND     ──► negro SERVO │
     └──────────────────┘                          └─────────────────────────┘
```

| Origen | Destino | Nota |
|--------|---------|------|
| Hub **Port F** | Conector LEGO de la OpenMV | Señal PUPRemote + alimentación (`power=True`) |
| Hub **Port A** | Conector 2×3 de la LMS | Cable LEGO 6 pines |
| Hub **Port B** | Motor LEGO | Oscila `90° ↔ -90°` en bucle, ajeno a los otros dos enlaces |
| Servo **GND/+5V/señal** | LMS GND / 5V / **GPIO 21** | Igual que en `pruebas_servo_cam/` |

### ⚠️ Aviso de seguridad — alimentar la OpenMV desde Port F

Con `power=True`, el hub entrega hasta **8 V** en la línea de potencia del puerto (igual que en un motor). La OpenMV H7 Plus **no** tolera 8 V directo en su `VIN` (rango típico admitido ~3.6–5 V). **No conectes la línea de potencia del cable LEGO directo al `VIN` de la OpenMV.**

Necesitas un **regulador/buck 5 V** entre el cable de Port F y el `VIN`/GND de la OpenMV (lo mismo que la LMS ya hace internamente con su propio regulador). Sin ese regulador, existe riesgo real de dañar la cámara. Si no tienes uno a mano, la alternativa segura es dejar la OpenMV con su alimentación habitual (USB/batería) y usar Port F **solo para datos** (`power=False` en el firmware — ver §5).

---

## 3. Subir el firmware

### 3.1 OpenMV

Abre `openmv/deteccion_rampa_portF.py` en la IDE de OpenMV y guárdalo como `main.py` en la cámara (File → Save file, o `mpremote cp`). La detección (blobs, thresholds, secciones, score) es **idéntica** a `openmv/deportes/deteccion_rampa_v5.py`; lo único que cambió es la capa de comunicación (bloque `# ===== CAPA DE COMUNICACION =====`): `SerialTalk`/UART fue reemplazado por `PUPRemoteSensor` + canal `'cam'`.

Requiere `pupremote.py` + `lpf2.py` en el filesystem de la OpenMV (ya deberían estar ahí si usaste antes `vision_remote.py`/Port F).

### 3.2 LMS

```bash
./scripts/subir_lms.sh /dev/ttyUSB0
```

Pulsa **RESET** en la LMS después de subir. Esta LMS **no** tiene UART ni cliente de cámara: solo `ping` y `servo` (0–180°).

---

## 4. Preparar el hub (Pybricks)

En el proyecto Pybricks del hub debes tener juntos:

1. `pupremote_hub.py` — el mismo que ya usas en el resto del proyecto (no vive en este repo).
2. `vision_io.py` — copia de `pruebas_camF_servo/hub/vision_io.py`.
3. `lms_io.py` — copia de `pruebas_camF_servo/hub/lms_io.py`.
4. `test_continuo.py` — copia de `pruebas_camF_servo/hub/test_continuo.py` (**este se ejecuta**).

> Ojo: este `lms_io.py` es distinto al de `pruebas_servo_cam/hub/lms_io.py` (aquel registra también `cam`/`camst`; este solo `ping`/`servo`). No los mezcles en el mismo proyecto Pybricks.

Orden recomendado:

1. Cablea OpenMV → Port F, LMS → Port A (servo en GPIO 21), Motor → Port B.
2. Sube el firmware de la OpenMV (§3.1) y de la LMS (§3.2).
3. Enciende el hub y ejecuta `test_continuo.py`.
4. La matriz cuenta intentos mientras conecta ambos enlaces; luego carita feliz (verde). Si alguno de los dos no conecta en ~60 s, el programa termina con `OSError` (revisa cable/puerto/RESET).

---

## 5. Restricción dura de Pybricks (no crear dispositivos dentro del multitask)

**Confirmado con hardware real (14-jul-2026):** los objetos de dispositivo (`PUPRemoteHub`, `Motor`, sensores…) **solo pueden crearse antes de que empiece el multitasking** (antes de `run_task()`/`multitask()`). Intentar volver a crear `PUPRemoteHub(...)` dentro de una tarea en marcha lanza:

```text
RuntimeError: This can only be called before multitasking starts.
```

Por eso `vision_io.conectar()` y `lms_io.conectar()` se llaman **antes** de `run_task(main())` en `test_continuo.py` (igual que `motor_b = Motor(Port.B)`), y **nunca** se recrean dentro de `watchdog()`. El firmware Pybricks moderno resincroniza el puerto solo cuando el cable físico vuelve ([pybricks/support#43](https://github.com/pybricks/support/issues/43)): basta con seguir llamando `process_async()`/`call_multitask()` sobre el **mismo** objeto para que las llamadas vuelvan a funcionar cuando el cable regrese, sin recrear nada.

Este mismo patrón (ya probado en `pruebas_servo_cam/hub/lms_io.py`) se replicó en `vision_io.py` (Port F) y `lms_io.py` (Port A) de esta carpeta, como **dos watchdogs independientes**: uno por cada enlace PUPRemote. Si Port F cae, solo `vision_io` pasa a `RECONECTANDO`/`ENODEV`; Port A y el motor de Port B siguen funcionando normalmente, y viceversa.

Estados de depuración expuestos por ambos módulos (`estado()`):

| Estado | Significado |
|--------|-------------|
| `OK` | Última llamada real funcionó |
| `TIMEOUT` | Hubo `OSError` pero no es "sin dispositivo" (enlace lento/inestable) |
| `ENODEV` | El puerto no tiene nada conectado (cable suelto, dispositivo apagado) |
| `RECONECTANDO` | El watchdog sigue reintentando sobre el mismo objeto |
| `RECUPERADA` | Una llamada acaba de volver a funcionar (transitorio, pasa a `OK`) |

---

## 6. Qué hace `test_continuo.py`

Corre **6 tareas en paralelo** (Pybricks `multitask`):

1. `tarea_vision()` — lee `(zona, naranja, morado)` directo de Port F.
2. `tarea_servo()` — mueve el servo de la LMS (Port A) según la última `zona` leída: `zona 0 → 0°`; `zona 1..8 → 0..180°`.
3. `tarea_motor_b()` — motor en **Port B** oscilando `90° ↔ -90°`, ajeno a los dos enlaces PUPRemote.
4. `vision_io.watchdog()` — único responsable de reconectar y mantener vivo el enlace de Port F.
5. `lms_io.watchdog()` — único responsable de reconectar y mantener vivo el enlace de Port A.
6. `tarea_salida()` — pulsa **BLUETOOTH** para salir (deja el servo en 0°).

La luz del hub refleja el **peor** de los dos estados de enlace: verde = ambos `OK`/`RECUPERADA`, naranja = alguno `TIMEOUT`/`RECONECTANDO`, rojo = alguno `ENODEV`.

---

## 7. Pruebas recomendadas

1. **Solo LMS:** conecta solo Port A, corre un script mínimo con `lms_io.conectar()` + `ping()` + `set_servo_angle(0/90/180)`.
2. **Solo OpenMV (Port F):** corre `test_continuo.py` con la LMS desconectada; confirma que `tarea_vision` imprime zonas variables y que `lms_io` queda en `RECONECTANDO`/`ENODEV` sin tumbar el programa.
3. **Integrado:** cámara + servo(zona) + motor B funcionando los tres a la vez.
4. **Desconectar Port A:** el motor B y la lectura de cámara (Port F) deben seguir funcionando; al reconectar el cable (y RESET en la LMS si hace falta), el servo vuelve a moverse solo.
5. **Desconectar Port F:** el motor B y el servo (con el último ángulo conocido) deben seguir funcionando; `tarea_vision` reporta `ENODEV` sin tumbar el programa; al reconectar, la lectura de cámara vuelve sola.

---

## 8. Rango del servo

Igual que en `pruebas_servo_cam/`: **0–180°**, `min_pulse=500`/`max_pulse=2500` como punto de partida (SG90/Geekservo). Ajusta esos valores en `lms/main_servo_only.py` si el brazo no llega a un extremo o se pasa.

---

## 9. Fuera de alcance

- Cambios a `pruebas_servo_cam/` (queda intacto como experimento con UART LMS↔OpenMV).
- TCS3200 / `lms_connect.py`.
- Lógica de misión Rampa (navegación, disparo).
- Alimentación externa distinta de la del propio hub.
