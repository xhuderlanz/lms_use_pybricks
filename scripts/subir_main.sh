#!/bin/bash
# Sube main.py a la LMS-ESP32 y reinicia la placa.
# Uso: ./scripts/subir_main.sh [/dev/ttyUSB0]

PORT="${1:-/dev/ttyUSB0}"
MPREMOTE="${HOME}/.local/bin/mpremote"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -e "$PORT" ]]; then
    echo "Error: no existe $PORT"
    echo "Conecta la LMS-ESP32 por USB y revisa: ls /dev/ttyUSB*"
    exit 1
fi

echo "Conectando a $PORT..."
"$MPREMOTE" connect "$PORT" ls
echo "Subiendo lms/main.py..."
"$MPREMOTE" connect "$PORT" cp "$ROOT/lms/main.py" :main.py
echo "Reiniciando placa (Ctrl+D)..."
"$MPREMOTE" connect "$PORT" exec "import machine; machine.reset()"
echo "Listo. Ahora ejecuta hub/pruebas/hub_chat.py en el Prime Hub."
