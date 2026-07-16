#!/bin/bash
# Sube firmware unificado (servo + TCS3200) a la LMS
PORT="${1:-/dev/ttyUSB0}"
MP="${HOME}/.local/bin/mpremote"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -e "$PORT" ]]; then
    echo "Error: no existe $PORT"
    exit 1
fi

"$MP" connect "$PORT" cp "$ROOT/lms/lib/tcs3200.py" :
"$MP" connect "$PORT" cp "$ROOT/lms/main_unificado.py" :main.py
echo "Listo: main_unificado.py -> main.py"
echo "Modos: ping | servo | rgb | color"
echo "Reinicia la LMS (RESET)."
