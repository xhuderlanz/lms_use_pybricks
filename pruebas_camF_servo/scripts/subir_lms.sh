#!/bin/bash
# Sube pruebas_camF_servo/lms/main_servo_only.py a la LMS como main.py
PORT="${1:-/dev/ttyUSB0}"
MP="${HOME}/.local/bin/mpremote"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -e "$PORT" ]]; then
    echo "Error: no existe $PORT"
    exit 1
fi

"$MP" connect "$PORT" cp "$ROOT/lms/main_servo_only.py" :main.py
echo "lms/main_servo_only.py subido como main.py"
echo "Modos: ping | servo(0-180)"
echo "Esta LMS ya NO tiene camara ni UART: la OpenMV va directo al hub por Port F."
echo "Cablea la LMS solo a Port A (senal servo = GPIO 21)."
echo "Reinicia la LMS (RESET) antes de usar el hub."
echo "En el hub usa hub/lms_io.py + hub/vision_io.py + hub/test_continuo.py."
