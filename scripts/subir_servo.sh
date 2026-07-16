#!/bin/bash
# Sube main_servo.py a la LMS como main.py
PORT="${1:-/dev/ttyUSB0}"
MP="${HOME}/.local/bin/mpremote"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -e "$PORT" ]]; then
    echo "Error: no existe $PORT"
    exit 1
fi

"$MP" connect "$PORT" cp "$ROOT/lms/main_servo.py" :main.py
echo "lms/main_servo.py subido como main.py"
echo "Reinicia la LMS (RESET) antes de usar el hub."
