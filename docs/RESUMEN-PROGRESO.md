# Resumen de progreso: LMS-ESP32 + Servo + OpenMV con Pybricks

**Última actualización:** 11 de julio de 2026  
**Sistema:** Linux Mint (usuario `tropicalforce`)  
**Objetivo general:** Conectar una placa LMS-ESP32 a un LEGO Prime Hub (con Pybricks), añadir un servomotor y una cámara OpenMV, probando todo por etapas.

---

## 1. Contexto y hardware

| Elemento | Detalle |
|----------|---------|
| Hub LEGO | **SPIKE Prime Hub** con firmware **Pybricks 4.0.x** (slots múltiples) |
| Placa expansión | **LMS-ESP32 v2.0** (Anton's Mindstorms) |
| Firmware LMS-ESP32 | **MicroPython v1.25.0** (flasheado OK) |
| Periféricos objetivo | Servomotor (GPIO 21) + cámara OpenMV (UART) |
| Navegador | Brave (Bluetooth) / **Chrome o Chromium** (firmware USB) |
| Editor | Cursor en Linux Mint |
| Proyecto código | `/home/tropicalforce/lms-esp32-proyecto/` |

### Documentos en `/home/tropicalforce/`
- `documento.md` — Guía completa de investigación del LMS-ESP32
- `tutorial-lms-esp32-servo-openmv.md` — Tutorial paso a paso
- `RESUMEN-PROGRESO.md` — Este archivo
- `pybricks-api/` — Documentación Pybricks clonada y compilada

---

## 2. Problemas resueltos (historial)

### 2.1 Web Bluetooth en Brave (Linux Mint)
- **Solución:** Flags `brave-web-bluetooth-api` y `enable-experimental-web-platform-features` → Enabled.
- **Estado:** ✅ RESUELTO.

### 2.2 Documentación Pybricks local
- Clonado `pybricks-api`, doc HTML en `/home/tropicalforce/pybricks-api/doc/main/build/html/index.html`
- **Estado:** ✅ RESUELTO.

### 2.3 Grupo `dialout` para USB serie
- **Solución:** `sudo usermod -aG dialout tropicalforce`
- **Estado:** ✅ RESUELTO.

### 2.4 Límite de paquete PUPRemote (`Payload exceeds maximum packet size`)
- **Solución:** Formato `"b"` (1 byte) en lugar de `"repr"` para mensajes cortos.
- **Estado:** ✅ RESUELTO.

### 2.5 Botón CENTER para el chat
- **Solución:** LEFT/RIGHT (elegir) + BLUETOOTH (enviar).
- **Estado:** ✅ RESUELTO.

### 2.6 Consola Pybricks solo lectura
- **Solución:** Interacción por botones del hub; terminal solo en LMS con `mpremote`/`miniterm`.
- **Estado:** ✅ RESUELTO.

### 2.7 Viper IDE bloqueado por `main.py`
- **Solución:** Abandonado Viper. Flujo actual: **terminal + mpremote + Cursor**.
- **Estado:** ✅ RESUELTO.

### 2.8 `ENODEV` al reiniciar programa del hub
- **Causa:** Al parar el hub se corta el heartbeat; la LMS queda en estado inconsistente.
- **Solución:** Código con **reintentos** en el hub; **RESET** en la LMS antes de volver a ejecutar; orden: hub en Play → esperar conexión.
- **Estado:** ✅ RESUELTO.

### 2.9 Arranque en frío sin USB en la LMS
- **Causa:** La LMS no tiene energía hasta que el hub ejecuta un programa PUPRemote.
- **Solución:** `main.py` en la LMS + hub con reintentos largos (60 s); conectar en ~intento 27 (~13–30 s).
- **Estado:** ✅ RESUELTO (probado sin USB).

### 2.10 `boot.py` roto en la LMS
- **Causa:** Importaba `test_dut` que no existía.
- **Solución:** Reemplazado por `boot.py` vacío.
- **Estado:** ✅ RESUELTO.

### 2.11 Error firmware hub: `SecurityError: Access denied`
- **Causa:** Faltaban reglas udev en Linux para WebUSB.
- **Solución:** Instalado `/etc/udev/rules.d/50-pbrick.rules`; usar **Chrome/Chromium** (no Brave) para flashear; reconectar hub en modo DFU.
- **Estado:** ✅ RESUELTO. Firmware Pybricks 4.0 instalado.

### 2.12 `AssertionError: Expected 'ping' as mode 0, but got 'echo'`
- **Causa:** Orden de comandos PUPRemote distinto entre LMS y hub.
- **Solución:** Mismo orden en ambos lados (ej. `ping` → `echo` → `inbox`).
- **Estado:** ✅ RESUELTO.

### 2.13 Prueba local del servo (Etapa 2A)
- **Qué se hizo:** Servo cableado a GPIO 21; LMS conectada solo por USB (sin hub); prueba con `test_servo_local.py` vía `mpremote`.
- **Comando usado:**
  ```bash
  cd ~/lms-esp32-proyecto
  ~/.local/bin/mpremote connect /dev/ttyUSB0 run lms/tests/test_servo_local.py
  ```
- **Resultado:** Secuencia 0° → -90° → 90° → 0° con mensaje `OK — servo responde`.
- **En placa:** `main.py` = `main_servo.py` (ping + servo, listo para el hub).
- **Estado:** ✅ RESUELTO (hardware servo OK en LMS).

---

## 3. Flujo de trabajo actual

| Herramienta | Rol |
|-------------|-----|
| **Cursor** | Editar código en `lms-esp32-proyecto/` |
| **mpremote** | Subir/ejecutar archivos en la LMS (`~/.local/bin/mpremote`) |
| **miniterm** | REPL serie (`python3 -m serial.tools.miniterm /dev/ttyUSB0 115200`) |
| **Pybricks Code** | Programar hub por Bluetooth; slots 1–5 |
| **Chrome/Chromium** | Instalar/actualizar firmware del hub por USB |
| **Viper** | Ya NO se usa |

### Comandos clave
```bash
cd ~/lms-esp32-proyecto

# Listar archivos en la LMS
~/.local/bin/mpremote connect /dev/ttyUSB0 ls

# Ver main.py en la LMS
~/.local/bin/mpremote connect /dev/ttyUSB0 cat main.py

# Subir main servo
./scripts/subir_servo.sh

# Subir main ping/chat unificado
~/.local/bin/mpremote connect /dev/ttyUSB0 cp main_unified.py :main.py

# Probar servo local (sin hub)
~/.local/bin/mpremote connect /dev/ttyUSB0 run lms/tests/test_servo_local.py

# Reiniciar LMS
~/.local/bin/mpremote connect /dev/ttyUSB0 exec "import machine; machine.reset()"
```

**Nota:** No uses `mpremote` y `miniterm` a la vez (bloquean el puerto).

---

## 4. Estado de las etapas del tutorial

| Etapa | Descripción | Estado |
|-------|-------------|--------|
| **1A** | Ping Hub ↔ LMS-ESP32 (PUPRemote) | ✅ FUNCIONA |
| **1A+** | Chat interactivo bidireccional | ✅ FUNCIONA (formato `"b"`) |
| **1A++** | Arranque en frío sin USB en LMS | ✅ FUNCIONA (~13–30 s) |
| **1B** | Ping LMS-ESP32 ↔ OpenMV (SerialTalk) | ⬜ PENDIENTE |
| **1C** | Ping en cadena Hub → LMS → OpenMV | ⬜ PENDIENTE |
| **2A** | Servo local en LMS-ESP32 | ✅ FUNCIONA (probado 11-jul-2026, solo USB) |
| **2B** | Servo controlado desde el hub | 🟡 Código listo (`slot3_servo.py`) — **siguiente paso** |
| **3** | OpenMV + servo integrados | ⬜ PENDIENTE |

---

## 5. Sistema de slots en el Prime Hub (Pybricks 4.0)

El hub tiene **5 slots** de programas. El punto en la matriz 5×5 indica el slot activo.

| Acción | Cómo |
|--------|------|
| Elegir slot | LEFT / RIGHT (programa parado) |
| Ejecutar slot | Botón central (CENTER) |
| Guardar programa en slot | Seleccionar slot → Play en Pybricks |
| Apagar y guardar | CENTER 3 segundos |

### Asignación actual recomendada

| Slot | Archivo hub | Función |
|------|-------------|---------|
| **1** | `slot1_encender.py` | Encender/mantener LMS (ping + LEDs) |
| **2** | `slot2_chat.py` | Chat con LMS (LEFT/RIGHT/BLUETOOTH) |
| **3** | `slot3_servo.py` | Servo: LEFT=-90°, RIGHT=+90°, BT=0° |
| **4** | `slot4_motor_servo.py` | Motor Port B → ángulo servo (-90° … +90°), BT=0° |
| 5 | (libre) | Futuro: OpenMV, misiones |

### Uso sin PC
1. Encender hub (sin USB en LMS).
2. **Slot 1** → esperar carita + **1** (LMS encendida).
3. Parar (CENTER).
4. **Slot 2** o **Slot 3** según lo que necesites.

---

## 6. Archivos del proyecto (`~/lms-esp32-proyecto/`)

Ver `README.md` en la raíz para la estructura completa.

### LMS-ESP32 (`lms/` — subir como `main.py` según la tarea)

| Archivo | Uso actual |
|---------|------------|
| `lms/main_servo.py` | **Activo en placa** (`main.py`) — ping + servo (GPIO 21) |
| `lms/main_unified.py` | ping + echo + inbox (para slot 2 chat) |
| `lms/main_ping_fast.py` | Solo ping (pruebas mínimas) |
| `lms/main_tcs3200.py` | TCS3200 unificado — hub llama `rgb()` o `color()` |
| `lms/lib/tcs3200.py` | Driver del sensor de color |
| `lms/tests/test_servo_local.py` | ✅ Probado — servo 0/-90/90/0° con USB, sin hub |
| `lms/boot.py` | Vacío (corregido) |

### Hub Pybricks (`hub/` — requiere `pupremote_hub.py` en el proyecto)

| Archivo | Uso |
|---------|-----|
| `hub/slots/slot1_encender.py` | Slot 1 — alimentar LMS |
| `hub/slots/slot2_chat.py` | Slot 2 — chat |
| `hub/slots/slot3_servo.py` | Slot 3 — control servo con botones |
| `hub/slots/slot4_motor_servo.py` | Slot 4 — motor Port B controla ángulo servo |
| `hub/pruebas/hub_ping_led.py` | Referencia ping con LEDs |
| `hub/tcs3200/hub_tcs3200_calib.py` | Calibración TCS3200 |
| `hub/tcs3200/hub_tcs3200_led.py` | Luz según color detectado |
| `hub/deportes/vision_remote.py` | Cliente PUPRemote cámara OpenMV |
| `hub/deportes/test_cam_lms.py` | Prueba cámara + LMS |
| `hub/deportes/Rampa_con_camara_26_de_septiembre.py` | Robot rampa completo |

### OpenMV (`openmv/`)

| Archivo | Uso |
|---------|-----|
| `openmv/deportes/detección_rampa_v3 1.py` | Visión rampa (8 secciones) |

### Scripts (`scripts/`)

| Archivo | Función |
|---------|---------|
| `scripts/subir_servo.sh` | Sube `lms/main_servo.py` → `main.py` |
| `scripts/subir_main.sh` | Sube `lms/main.py` genérico |
| `scripts/subir_tcs3200.sh` | Sube `lms/main_tcs3200.py` + driver |

---

## 7. Reglas técnicas aprendidas

### Alimentación LMS sin USB
- El hub **no alimenta** el puerto sin ejecutar un programa PUPRemote.
- No existe API Pybricks para forzar 5V sin código.
- `power=True` + heartbeat en bucle `p.process()` / `p.call()` mantiene los 5V.
- LED rojo LMS encendido = hay 5V.

### Orden de comandos PUPRemote (crítico)
Los modos deben coincidir **exactamente** en LMS y hub:

**Para servo (`main_servo.py`):**
```
0: ping   1: servo
```

**Para chat (`main_unified.py`):**
```
0: ping   1: echo   2: inbox
```

### Reconexión tras parar el hub
1. RESET en la LMS (o replug USB).
2. Ejecutar programa hub con reintentos.
3. Esperar 15–30 s en arranque en frío.

---

## 8. Cableado

### LMS ↔ Hub
- Cable 6 pines → **Puerto A**

### Servo SG90 (Etapa 2)
| Servo | LMS-ESP32 |
|-------|-----------|
| GND (marrón/negro) | GND |
| +5V (rojo) | 5V |
| Señal (naranja/amarillo) | **GPIO 21** |

**Calibración SG90 en código:**
```python
Servo(21, min_pulse=500, max_pulse=2500, min_angle=-90, max_angle=90)
```

### OpenMV (pendiente Etapa 1B)
```
OpenMV P4 (TX) → GPIO 19 (RX)
OpenMV P5 (RX) ← GPIO 18 (TX)
OpenMV GND     → GND
```

### Pines LMS-ESP32 v2.0 (referencia)
| Uso | Pin |
|-----|-----|
| UART al hub | GPIO 7, 8 (NO tocar) |
| Servo | GPIO 21 |
| UART OpenMV | GPIO 19 (RX) / 18 (TX) |
| NeoPixel | GPIO 25 |
| No usar | GPIO 1, 3, 9, 10 |

---

## 9. Controles actuales por slot

### Slot 1 — Encender LMS
- Matriz: cuenta segundos (naranja) → carita feliz → **1** parpadeando (verde)

### Slot 2 — Chat
- LEFT/RIGHT: elegir mensaje (H/P/O/B/S/N)
- BLUETOOTH: enviar a LMS
- Requiere `main_unified.py` en la LMS

### Slot 3 — Servo (botones)
- LEFT: **-90°** (matriz **L**)
- RIGHT: **+90°** (matriz **R**)
- BLUETOOTH: **0°** centro (matriz **0**)
- Requiere `main_servo.py` en la LMS

### Slot 4 — Servo (motor Port B)
- Gira el motor a mano: ángulo 1:1 al servo (limitado -90° … +90°)
- Matriz muestra el ángulo actual
- BLUETOOTH: reset motor y servo a **0°**
- Requiere `main_servo.py` en la LMS

---

## 10. Próximos pasos

1. **Etapa 2B — Servo desde el hub:**
   - Confirmar `main_servo.py` en la LMS (`./scripts/subir_servo.sh` si hace falta).
   - Desconectar USB de la LMS; cable LMS ↔ hub (Puerto A) + servo en GPIO 21.
   - Subir `slot3_servo.py` al **slot 3** en Pybricks Code.
   - Ejecutar slot 3: LEFT = -90°, RIGHT = +90°, BLUETOOTH = 0°.
   - Si falla conexión: RESET en LMS → slot 3 con reintentos (hasta ~60 s).
2. **Etapa 1B:** cablear OpenMV (GPIO 18/19) y ping SerialTalk.
3. **Etapa 1C:** cadena Hub → LMS → OpenMV.
4. **Etapa 3:** visión + servo integrados.
5. Opcional: combinar chat + servo en un `main.py` unificado (más modos PUPRemote).

---

## 10.1 Sesión 11-jul-2026 — Servo local

| Paso | Detalle |
|------|---------|
| Cableado | Servo GND/5V/señal → GND/5V/GPIO 21 en LMS |
| Conexión PC | Solo USB (`/dev/ttyUSB0`), hub desconectado |
| Prueba | `mpremote ... run lms/tests/test_servo_local.py` |
| Salida | `Prueba servo GPIO 21` → ángulos 0, -90, 90, 0 → `OK — servo responde` |
| Firmware LMS | `main.py` = ping + servo (`main_servo.py`) |

**Conclusión:** El servo responde correctamente desde la LMS. El siguiente hito es controlarlo desde el Prime Hub (slot 3).

---

## 11. Enlaces útiles

| Recurso | URL |
|---------|-----|
| Pybricks IDE | https://code.pybricks.com |
| Pybricks en Linux | https://pybricks.com/project/pybricks-on-linux/ |
| Firmware releases hub | https://github.com/pybricks/pybricks-micropython/releases |
| Flasher LMS-ESP32 | https://firmware.antonsmindstorms.com |
| PUPRemote | https://github.com/AntonsMindstorms/PUPRemote |
| pupremote_hub.py | https://github.com/AntonsMindstorms/PUPRemote/blob/master/src/pupremote_hub.py |
| SerialTalk | https://github.com/AntonsMindstorms/SerialTalk |
| Pinout LMS-ESP32 v2 | https://www.antonsmindstorms.com/docs/lms-esp32-v2-pinout/ |
| Brownout / alimentación | https://www.antonsmindstorms.com/2026/04/30/why-does-my-lms-esp32-program-only-work-with-usb-plugged-in/ |
| Hub menu múltiples programas | https://pybricks.com/project/spike-hub-menu/ |

---

*Archivo de continuidad para retomar el proyecto en una nueva sesión de chat.*
