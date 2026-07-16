#!/bin/bash
# Sube pruebas_servo_cam/lms/main_test_servo_cam.py a la LMS como main.py
PORT="${1:-/dev/ttyUSB0}"
MP="${HOME}/.local/bin/mpremote"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -e "$PORT" ]]; then
    echo "Error: no existe $PORT"
    exit 1
fi

"$MP" connect "$PORT" cp "$ROOT/pruebas_servo_cam/lms/main_test_servo_cam.py" :main.py
echo "pruebas_servo_cam/lms/main_test_servo_cam.py subido como main.py"
echo "Modos: ping | servo(0-180) | cam(OpenMV real via SerialTalk, GPIO 33 TX / 19 RX)"
echo "Requiere libreria 'serialtalk' en la LMS. La OpenMV debe estar conectada solo a estos pines (no al hub)."
echo "Reinicia la LMS (RESET) antes de usar el hub."
echo "En el hub usa lms_io.py + test_servo_cam.py (NO lms_connect.py)."
