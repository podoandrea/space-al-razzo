"""
chiavetta.py
------------
Copia un file sulla prima chiavetta USB trovata.

- Windows (prove sul PC): usa la prima unita' rimovibile (es. E:\\).
- Raspberry Pi OS Lite: le chiavette non vengono montate da sole.
  Se non e' gia' montata, la chiavetta viene montata su /mnt/chiavetta,
  il file viene copiato e poi viene smontata subito: si puo' togliere
  appena compare il messaggio a schermo. Il permesso di montare senza
  password lo aggiunge sistema/installa.sh (/etc/sudoers.d/spaceal-chiavetta).

Formati supportati sul Pi: FAT32 ed exFAT (quelli delle chiavette nuove).
"""

import glob
import os
import shutil
import subprocess
import sys

PUNTO_MONTAGGIO = "/mnt/chiavetta"


def _unita_windows():
    import ctypes
    from string import ascii_uppercase

    DRIVE_REMOVABLE = 2
    maschera = ctypes.windll.kernel32.GetLogicalDrives()
    for i, lettera in enumerate(ascii_uppercase):
        radice = f"{lettera}:\\"
        if maschera >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(radice) == DRIVE_REMOVABLE:
            if os.path.isdir(radice):  # lettore di schede vuoto = non pronto
                return radice
    return None


def _gia_montata_linux():
    """Chiavetta gia' montata (es. dal desktop): ritorna la cartella."""
    with open("/proc/mounts", encoding="utf-8") as f:
        for riga in f:
            dispositivo, cartella = riga.split()[:2]
            cartella = cartella.replace("\\040", " ")
            # Solo le cartelle dove si montano le chiavette, mai "/" o /boot
            if dispositivo.startswith("/dev/sd") and cartella.startswith(
                ("/media/", "/run/media/", "/mnt/")
            ):
                return cartella
    return None


def _dispositivo_linux():
    # Sul Raspberry la microSD e' mmcblk0: ogni /dev/sdX e' un disco USB
    for disco in sorted(glob.glob("/sys/block/sd*")):
        nome = os.path.basename(disco)
        partizioni = sorted(glob.glob(f"{disco}/{nome}[0-9]*"))
        return "/dev/" + os.path.basename(partizioni[0] if partizioni else disco)
    return None


def chiavetta_presente():
    """C'e' una chiavetta USB inserita? (non la monta)"""
    try:
        if sys.platform == "win32":
            return _unita_windows() is not None
        if sys.platform.startswith("linux"):
            return bool(_gia_montata_linux() or _dispositivo_linux())
    except OSError:
        pass
    return False


def _esegui(*comando):
    return subprocess.run(
        ["sudo", "-n", *comando], capture_output=True, text=True, timeout=20
    )


def copia_su_chiavetta(file):
    """Ritorna il percorso del file copiato, oppure None se non c'e' una chiavetta.
    Solleva OSError se la chiavetta c'e' ma la copia non riesce."""
    nome = os.path.basename(file)

    if sys.platform == "win32":
        radice = _unita_windows()
        if radice is None:
            return None
        return shutil.copy(file, os.path.join(radice, nome))

    if not sys.platform.startswith("linux"):
        return None

    cartella = _gia_montata_linux()
    if cartella:
        destinazione = shutil.copy(file, os.path.join(cartella, nome))
        os.sync()
        return destinazione

    dispositivo = _dispositivo_linux()
    if dispositivo is None:
        return None
    opzioni = f"uid={os.getuid()},gid={os.getgid()}"
    r = _esegui("/usr/bin/mount", "-o", opzioni, dispositivo, PUNTO_MONTAGGIO)
    if r.returncode != 0:
        raise OSError(f"impossibile montare la chiavetta: {r.stderr.strip()}")
    try:
        destinazione = shutil.copy(file, os.path.join(PUNTO_MONTAGGIO, nome))
        os.sync()
    finally:
        _esegui("/usr/bin/umount", PUNTO_MONTAGGIO)
    return destinazione
