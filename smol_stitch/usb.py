"""Put a design on a USB stick for the SE700, then eject it.

The SE700 reads .pes files from a USB flash drive plugged into the port on
its right side (Operation Manual 888-P10, page 80). Brother doesn't name a
file system; FAT32 ("MS-DOS (FAT)" in Disk Utility) is what every Brother
machine reads, so that's what we check for.
"""

import os
import plistlib
import re
import shutil
import subprocess

GOOD_FS = {"msdos", "fat32", "ms-dos (fat32)", "ms-dos (fat)"}


def _diskutil_info(volume):
    try:
        out = subprocess.run(["/usr/sbin/diskutil", "info", "-plist", volume],
                             capture_output=True, check=True).stdout
        return plistlib.loads(out)
    except (subprocess.CalledProcessError, plistlib.InvalidFileException, FileNotFoundError):
        return {}


def sticks():
    """[(path, info)] for mounted removable drives (USB sticks, SD cards)."""
    found = []
    if not os.path.isdir("/Volumes"):
        return found
    for name in sorted(os.listdir("/Volumes")):
        path = os.path.join("/Volumes", name)
        if not os.path.ismount(path):
            continue
        i = _diskutil_info(path)
        removable = i.get("RemovableMedia") or i.get("Removable") or i.get("Ejectable")
        internal = i.get("Internal", False)
        if removable and not internal and i.get("BusProtocol") != "Disk Image":
            found.append((path, i))
    return found


def fs_ok(volume_info):
    fs = (volume_info.get("FilesystemType") or "").lower()
    name = (volume_info.get("FilesystemName") or volume_info.get("FilesystemUserVisibleName") or "").lower()
    return fs in GOOD_FS or "fat" in name and "exfat" not in name


def fs_name(volume_info):
    return (volume_info.get("FilesystemName") or volume_info.get("FilesystemUserVisibleName")
            or volume_info.get("FilesystemType") or "unknown")


def safe_name(path):
    """A short, plain file name the machine's list shows in full."""
    stem, ext = os.path.splitext(os.path.basename(path))
    stem = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_")[:16] or "design"
    return stem.upper() + ext.lower()


def copy(path, volume):
    dest = os.path.join(volume, safe_name(path))
    base, ext = os.path.splitext(dest)
    n = 2
    while os.path.exists(dest):
        dest = f"{base}_{n}{ext}"
        n += 1
    shutil.copyfile(path, dest)
    # macOS writes ._name sidecar files on FAT drives; the machine lists
    # them as broken designs, so remove ours.
    sidecar = os.path.join(volume, "._" + os.path.basename(dest))
    if os.path.exists(sidecar):
        os.remove(sidecar)
    return dest


def eject(volume):
    subprocess.run(["/usr/sbin/diskutil", "eject", volume], check=True,
                   capture_output=True)
