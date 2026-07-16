# LMS-ESP32 + Pybricks + OpenMV

## Estructura del proyecto

```
lms-esp32-proyecto/
├── lms/                    # Código que corre en la LMS-ESP32
│   ├── lib/                #   Librerías (tcs3200.py, etc.)
│   ├── tests/              #   Pruebas por USB (sin hub)
│   ├── main*.py            #   Programas para subir como main.py
│   └── boot.py
│
├── hub/                    # Código que corre en el Prime Hub (Pybricks)
│   ├── lms_connect.py      #   Conexión LMS (orden modos compartido)
│   ├── slots/              #   Slots 1–4 (encender, chat, servo, motor)
│   ├── pruebas/            #   Ping, chat, LEDs de prueba
│   ├── tcs3200/            #   Sensor de color TCS3200
│   └── deportes/           #   Robot rampa + cámara OpenMV
│
├── openmv/                 # Código que corre en la cámara OpenMV
│   └── deportes/
│
├── scripts/                # Scripts para subir código a la LMS por USB
└── docs/                   # Documentación y notas de progreso
```

## Subir código a la LMS

```bash
./scripts/subir_unificado.sh    # recomendado: servo + TCS3200 juntos
./scripts/subir_servo.sh        # solo servo (legacy)
```

## Orden modos PUPRemote (LMS + hub)

Todos los programas hub usan `hub/lms_connect.py` y registran modos **sin saltar**:

```
0=ping  1=servo  2=rgb  3=color
```

| Programa hub | Registra hasta |
|--------------|----------------|
| slot3, slot4, test_cam_lms | `servo` |
| hub_tcs3200_calib | `rgb` |
| hub_tcs3200_led | `color` |

## Hub Pybricks

Copia al proyecto: `pupremote_hub.py`, `lms_connect.py` y el programa que uses.
