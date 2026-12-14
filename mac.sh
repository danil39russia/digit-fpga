#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:$PATH"
if [ ! -s firmware/digit.svf ]; then
    echo "Нет firmware/digit.svf. Сначала собери проект в Quartus."
    exit 1
fi
shasum -a 256 -c results/svf.sha256
if ! command -v openFPGALoader >/dev/null; then
    if ! command -v brew >/dev/null; then
        echo "Для установки openFPGALoader нужен Homebrew (https://brew.sh)."
        read -r -p "Запустить официальный установщик Homebrew? [y/N] " choice
        case "$choice" in
            y|Y|д|Д)
                installer=$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)
                /bin/bash -c "$installer" ;;
            *) exit 1 ;;
        esac
    fi
    brew install openfpgaloader
fi
if ! python3 -c 'import termios, encodings.cp1251' >/dev/null 2>&1; then
    brew install python
fi
echo "Проверка цепи JTAG через USB-Blaster (J1)"
scan=$(openFPGALoader -c usb-blaster --detect -v 2>&1) || { echo "$scan"; exit 1; }
echo "$scan"
echo "$scan" | grep -Eiq '20f10dd|EP4CE6' || { echo "Не обнаружен ожидаемый чип"; exit 1; }
openFPGALoader -c usb-blaster -m firmware/digit.svf
sleep 1
exec python3 demo.py "$@"
