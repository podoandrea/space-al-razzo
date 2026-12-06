#!/bin/bash
# Installa lo schermo SPACE AL sul Raspberry Pi e lo fa partire
# all'accensione al posto della console. Da lanciare in questa cartella:
#     bash installa.sh
# Si puo' rilanciare piu' volte senza problemi.
set -e

CARTELLA="$(cd "$(dirname "$0")" && pwd)"
UTENTE="$(whoami)"

if [ "$UTENTE" = "root" ]; then
    echo "Lancia lo script come utente normale (senza sudo): bash installa.sh"
    exit 1
fi

echo "==> 1/6 Pacchetti di sistema"
sudo apt-get update
sudo apt-get install -y python3-pygame python3-rpi.gpio python3-venv \
    python3-dev cmake build-essential

echo "==> 2/6 Ambiente Python in $CARTELLA/.venv"
# --system-site-packages: usa il pygame di apt, gia' compilato per il Pi
python3 -m venv --system-site-packages "$CARTELLA/.venv"
"$CARTELLA/.venv/bin/pip" install pyrf24 || \
    echo "ATTENZIONE: pyrf24 non installato, la radio non funzionera'"

echo "==> 3/6 SPI (radio nRF24L01) e I2C (sensori meteo) attivi"
sudo raspi-config nonint do_spi 0 || true
sudo raspi-config nonint do_i2c 0 || true

echo "==> 4/6 Permesso di usare la chiavetta USB (salvataggio CSV)"
# Raspberry Pi OS Lite non monta da solo le chiavette: il programma la
# monta su /mnt/chiavetta solo per copiare il CSV, con questi comandi esatti.
sudo mkdir -p /mnt/chiavetta
REGOLA="$(mktemp)"
U_ID="$(id -u)"; G_ID="$(id -g)"
cat > "$REGOLA" <<FINE
$UTENTE ALL=(root) NOPASSWD: /usr/bin/mount -o uid=$U_ID\\,gid=$G_ID /dev/sd[a-z] /mnt/chiavetta, /usr/bin/mount -o uid=$U_ID\\,gid=$G_ID /dev/sd[a-z][0-9] /mnt/chiavetta, /usr/bin/umount /mnt/chiavetta
FINE
sudo visudo -cf "$REGOLA"  # controlla la sintassi prima di installarla
sudo install -m 0440 -o root -g root "$REGOLA" /etc/sudoers.d/spaceal-chiavetta
rm -f "$REGOLA"

echo "==> 5/6 Avvio pulito (niente arcobaleno, lamponi e scritte)"
if [ -f /boot/firmware/config.txt ]; then BOOT=/boot/firmware; else BOOT=/boot; fi
# Copia degli originali, fatta solo la prima volta
[ -f "$BOOT/config.txt.prima-spaceal" ] || sudo cp "$BOOT/config.txt" "$BOOT/config.txt.prima-spaceal"
[ -f "$BOOT/cmdline.txt.prima-spaceal" ] || sudo cp "$BOOT/cmdline.txt" "$BOOT/cmdline.txt.prima-spaceal"
for riga in "disable_splash=1" "hdmi_force_hotplug=1"; do
    grep -qx "$riga" "$BOOT/config.txt" || echo "$riga" | sudo tee -a "$BOOT/config.txt" > /dev/null
done
# cmdline.txt e' UNA SOLA riga: i parametri si aggiungono in fondo
sudo sed -i 's/console=tty1/console=tty3/' "$BOOT/cmdline.txt"
for param in quiet loglevel=3 logo.nologo vt.global_cursor_default=0 consoleblank=0; do
    grep -qw -- "${param%%=*}" "$BOOT/cmdline.txt" || sudo sed -i "1 s/\$/ $param/" "$BOOT/cmdline.txt"
done

echo "==> 6/6 Avvio automatico (servizio systemd)"
sed -e "s|__UTENTE__|$UTENTE|g" -e "s|__CARTELLA__|$CARTELLA|g" \
    "$CARTELLA/spaceal-schermo.service" \
    | sudo tee /etc/systemd/system/spaceal-schermo.service > /dev/null
sudo systemctl daemon-reload
sudo systemctl enable spaceal-schermo.service

echo
echo "Fatto! Riavvia con:  sudo reboot"
echo "Messaggi del programma:  journalctl -u spaceal-schermo -f"
