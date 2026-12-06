#!/bin/bash
# Installa lo schermo SPACE AL sul Raspberry Pi e lo fa partire
# all'accensione. Da lanciare dalla cartella valigetta-os:
#     bash sistema/installa.sh
set -e

CARTELLA="$(cd "$(dirname "$0")/.." && pwd)"
UTENTE="$(whoami)"

echo "==> Pacchetti di sistema (pygame, GPIO)"
sudo apt-get update
sudo apt-get install -y python3-pygame python3-rpi.gpio python3-venv

echo "==> Ambiente Python in $CARTELLA/.venv"
# --system-site-packages: usa il pygame di apt, gia' compilato per il Pi
python3 -m venv --system-site-packages "$CARTELLA/.venv"
"$CARTELLA/.venv/bin/pip" install pyrf24 || \
    echo "ATTENZIONE: pyrf24 non installato, la modalita' radio non funzionera'"

echo "==> Abilito SPI (per la radio nRF24L01)"
sudo raspi-config nonint do_spi 0 || true

echo "==> Chiavetta USB per salvare i CSV dei lanci"
# Raspberry Pi OS Lite non monta da solo le chiavette: il programma la
# monta su /mnt/chiavetta solo per copiare il CSV. Qui gli diamo il
# permesso di farlo senza password, e solo con questi comandi esatti.
sudo mkdir -p /mnt/chiavetta
REGOLA="$(mktemp)"
U_ID="$(id -u)"; G_ID="$(id -g)"
cat > "$REGOLA" <<FINE
$UTENTE ALL=(root) NOPASSWD: /usr/bin/mount -o uid=$U_ID\\,gid=$G_ID /dev/sd[a-z] /mnt/chiavetta, /usr/bin/mount -o uid=$U_ID\\,gid=$G_ID /dev/sd[a-z][0-9] /mnt/chiavetta, /usr/bin/umount /mnt/chiavetta
FINE
sudo visudo -cf "$REGOLA"  # controlla la sintassi prima di installarla
sudo install -m 0440 -o root -g root "$REGOLA" /etc/sudoers.d/spaceal-chiavetta
rm -f "$REGOLA"

echo "==> Servizio systemd"
sed -e "s|__UTENTE__|$UTENTE|g" -e "s|__CARTELLA__|$CARTELLA|g" \
    "$CARTELLA/sistema/spaceal-schermo.service" \
    | sudo tee /etc/systemd/system/spaceal-schermo.service > /dev/null
sudo systemctl daemon-reload
sudo systemctl enable spaceal-schermo.service

echo
echo "Fatto. Riavvia con:  sudo reboot"
echo "Log del programma:   journalctl -u spaceal-schermo -f"
