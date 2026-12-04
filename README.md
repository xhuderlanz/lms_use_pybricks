# LMS-ESP32 + Pybricks + OpenMV

## Project structure

```
lms-esp32-proyecto/
├── lms/                    # Code that runs on the LMS-ESP32
│   ├── lib/                #   Libraries (tcs3200.py, etc.)
│   ├── tests/              #   USB tests (no hub)
│   ├── main*.py            #   Programs to upload as main.py
│   └── boot.py
│
├── hub/                    # Code that runs on the Prime Hub (Pybricks)
│   ├── lms_connect.py      #   LMS connection (shared mode order)
│   ├── slots/              #   Slots 1–4 (power on, chat, servo, motor)
│   ├── pruebas/            #   Ping, chat, test LEDs
│   ├── tcs3200/            #   TCS3200 color sensor
│   └── deportes/           #   Ramp robot + OpenMV camera
│
├── openmv/                 # Code that runs on the OpenMV camera
│   └── deportes/
│
├── scripts/                # Scripts to upload code to the LMS over USB
└── docs/                   # Documentation and progress notes
```

## Upload code to the LMS

```bash
./scripts/subir_unificado.sh    # recommended: servo + TCS3200 together
./scripts/subir_servo.sh        # servo only (legacy)
```

## PUPRemote mode order (LMS + hub)

All hub programs use `hub/lms_connect.py` and register modes **without skipping**:

```
0=ping  1=servo  2=rgb  3=color
```

| Hub program | Registers up to |
|--------------|----------------|
| slot3, slot4, test_cam_lms | `servo` |
| hub_tcs3200_calib | `rgb` |
| hub_tcs3200_led | `color` |

## Pybricks hub

Copy to the project: `pupremote_hub.py`, `lms_connect.py` and the program you use.
