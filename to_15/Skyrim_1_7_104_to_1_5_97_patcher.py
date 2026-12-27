import bsdiff4
from pathlib import Path
import ctypes
import hashlib
import sys
import os
import tkinter
from tkinter import messagebox
from tkinter import ttk
import webbrowser
import requests
import subprocess
import shutil
import winreg

root = tkinter.Tk()
root.withdraw()
root.attributes("-topmost", True)

class ProgressWindow:
    def __init__(self, title, label, maximum=100):
        self.win = tkinter.Toplevel()
        self.win.title(title)
        self.win.geometry("400x120")
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)

        tkinter.Label(self.win, text=label).pack(pady=(15, 5))

        self.bar = ttk.Progressbar(
            self.win,
            orient="horizontal",
            length=350,
            mode="determinate",
            maximum=maximum
        )
        self.bar.pack(pady=10)
        self.win.update()

    def increase_value(self, increase):
        self.bar["value"] += increase
        self.win.update()

    def update_max(self, maximum):
        self.bar["maximum"] = maximum
        self.win.update()

    def close(self):
        self.win.destroy()

def resource_path(relative_path):
    """Get absolute path for PyInstaller or normal run."""
    try:
        base_path = sys._MEIPASS  # PyInstaller temp folder
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def gui_error(msg):
    messagebox.showerror("Skyrim 1.7.104 to 1.5.97 Downgrader", msg)
    sys.exit(1)

def sha256_file(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def read_checksums(file_path: Path):
    checksums = {}
    if not file_path.is_file():
        gui_error(f"{file_path} not found!")
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or ":" not in line:
                continue
            name, hashval = line.split(":", 1)
            checksums[name.strip().lower()] = hashval.strip()
    return checksums

def verify_checksum(file_path: Path, expected: str):
    actual = sha256_file(file_path)
    return actual.lower() == expected.lower()

def apply_patch(
    source_path: Path,
    patch_file: str,
    output_path: Path):
    try:
        bsdiff4.file_patch(str(source_path), str(output_path), str(patch_file))
    except Exception as e:
        gui_error(f"Failed to apply patch {patch_file}:\n{e}")

def find_file_case_insensitive(filename, base_dir):
    for f in Path(base_dir).iterdir():
        if f.is_file() and f.name.lower() == filename.lower():
            return f
    return None

def download_skse():
    progress_bar = ProgressWindow(
        f"Downloading SKSE 1.5.97",
        f"Downloading SKSE 1.5.97...",
    )
    try:
        r = requests.get("https://skse.silverlock.org/beta/skse64_2_00_20.7z", stream=True)
        r.raise_for_status()

        progress_bar.update_max(int(r.headers.get("Content-Length", 0)))
        with open(Path(resource_path("skse64_2_00_20.7z")), "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
                progress_bar.increase_value(len(chunk))
    except Exception as e:
        gui_error(f"Failed to download SKSE:\n{e}")
    finally:
        progress_bar.close()


def extract_skse_safe(base_dir):
    progress_bar = ProgressWindow(
        f"Extrating SKSE 1.5.97",
        f"Extrating files for SKSE 1.5.97...",
    )

    sevenzip_path = Path(resource_path("7z.exe"))
    archive_path = Path(resource_path("skse64_2_00_20.7z"))

    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            subprocess.run(
                [str(sevenzip_path), "x", str(archive_path), f"-o{tmpdir}", "-y"],
                check=True
            )
        except Exception as e:
            gui_error(f"7-Zip extraction failed: {e}")
            progress_bar.close()

        skse_root = Path(tmpdir) / "skse64_2_00_20"
        progress_bar.update_max(len(list(skse_root.iterdir())))
        for item in skse_root.iterdir():
            progress_bar.increase_value(1)
            target = base_dir / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)
        progress_bar.close()

def get_skyrim_install_from_registry():
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SOFTWARE\WOW6432Node\Bethesda Softworks\Skyrim Special Edition")
        path, _ = winreg.QueryValueEx(key, "Installed Path")
        winreg.CloseKey(key)
        return Path(path)
    except FileNotFoundError:
        return None

def locate_skyrim_directory():
    if Path("SkyrimSE.exe").is_file():
        return Path(".")
    reg_path = get_skyrim_install_from_registry()
    if reg_path:
        if messagebox.askyesno("Skyrim Directory Detected",
                               f"SkyrimSE.exe not found in current folder.\n"
                               f"Found installation in:\n{reg_path}\nUse this directory?"):
            os.chdir(reg_path)
            return Path(".")
    gui_error("SkyrimSE.exe not found and no valid registry path confirmed.")

def check_and_patch(
    base_dir,
    checksums,
    old_backup_dir,
    new_backup_dir,
    old_file_name,
    new_file_name,
    old_checksum_key,
    new_checksum_key,
    patch_file
):
    old_file = find_file_case_insensitive(old_file_name, base_dir)
    if not old_file:
        gui_error(f"{old_file_name} not found.")
    if old_checksum_key not in checksums or not verify_checksum(old_file, checksums[old_checksum_key]):
        gui_error(
            f"{old_file_name} does not match expected 1.7.104 checksum. "
            "This downgrade patcher only works on the Steam version of Skyrim Special Edition version 1.7.104. "
            "Please make sure your Skyrim is fully upgraded and verified via Steam before running this patcher."
        )
    shutil.move(old_file, old_backup_dir / old_file_name)
    apply_patch(old_backup_dir / old_file_name, resource_path(patch_file), base_dir / new_file_name)
    new_file = find_file_case_insensitive(new_file_name, base_dir)
    if new_checksum_key in checksums and not verify_checksum(new_file, checksums[new_checksum_key]):
        gui_error(
            f"Patched {old_file_name} checksum does NOT match expected 1.5.97 file! "
            "Something went terribly wrong. I am so sorry."
        )
    shutil.copy(new_file, new_backup_dir / new_file_name)

def all_ae_files_present():
    with open(Path(resource_path("list_of_ae_files.txt")), "r", encoding="utf-8") as f:
        for line in f:
            file_name = line.strip()
            if file_name:
                continue
            if not (Path("Data") / file_name).exists():
                return False
    return True

def install_controlmap(base_dir: Path):
    target_dir = base_dir / "Data" / "Interface" / "Controls" / "PC"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "controlmap.txt"
    shutil.copy2(resource_path("controlmap.txt"), target)

def remove_content_catalogue():
    file_path = os.path.join(
        os.environ["LOCALAPPDATA"],
        "Skyrim Special Edition",
        "ContentCatalog.txt",
    )
    if os.path.exists(file_path):
        os.remove(file_path)
        messagebox.showinfo(
            "Deleting ContentCatalog.txt",
            f"Deleted {file_path}.",
        )

def main():
    base_dir = locate_skyrim_directory()

    checksums = read_checksums(Path(resource_path("Skyrim_1_7_104_to_1_5_97_patcher_checksums.txt")))

    # Check Anniversary Edition
    if not all_ae_files_present():
        ae_decision = messagebox.askyesnocancel(
            "Anniversary Edition Content Not Detected",
            "Looks like you don't have the Anniversary Edition content installed. "
            "You cannot download Anniversary Edition content from Bethesda.net after downgrading.\n"
            "You can skip this if you do not own Anniversary Edition.\n"
            "Would you like to open SkyrimSE.exe and log into Bethesda.net to download them now?"
        )
        if ae_decision == 1:
            subprocess.Popen([str(base_dir / "SkyrimSE.exe")])
        elif ae_decision is None:
            return

    backup_dir_17 = base_dir / "1.7.104 backup"
    backup_dir_17.mkdir(exist_ok=True)
    backup_dir_15 = base_dir / "1.5.97 backup"
    backup_dir_15.mkdir(exist_ok=True)
    backup_dir_17_data = backup_dir_17 / "data"
    backup_dir_17_data.mkdir(exist_ok=True)
    backup_dir_15_data = backup_dir_15 / "data"
    backup_dir_15_data.mkdir(exist_ok=True)

    progress_bar = ProgressWindow(
        f"Downgrading SkyrimSE to 1.5.97",
        f"Downgrading SkyrimSE to 1.5.97...",
        maximum=5,
    )
    # SkyrimSE.exe
    check_and_patch(
        base_dir=base_dir,
        checksums=checksums,
        old_backup_dir=backup_dir_17,
        new_backup_dir=backup_dir_15,
        old_file_name="SkyrimSE.exe",
        new_file_name="SkyrimSE.exe",
        old_checksum_key="skyrim_17.exe",
        new_checksum_key="skyrim_15.exe",
        patch_file="skyrim_1_7_104_to_1_5_97_patch.bsdiff",
    )
    progress_bar.increase_value(1)

    # bink2w64.dll
    check_and_patch(
        base_dir=base_dir,
        checksums=checksums,
        old_backup_dir=backup_dir_17,
        new_backup_dir=backup_dir_15,
        old_file_name="bink2w64.dll",
        new_file_name="binkw64.dll",
        old_checksum_key="bink2w64.dll",    
        new_checksum_key="binkw64.dll",
        patch_file="bink2w64_to_binkw64_patch.bsdiff",
    )
    progress_bar.increase_value(1)

    # steam_api64.dll
    check_and_patch(
        base_dir=base_dir,
        checksums=checksums,
        old_backup_dir=backup_dir_17,
        new_backup_dir=backup_dir_15,
        old_file_name="steam_api64.dll",
        new_file_name="steam_api64.dll",
        old_checksum_key="steam_api64_17.dll",
        new_checksum_key="steam_api64_15.dll",
        patch_file="steam_api64_1_7_104_to_1_5_97_patch.bsdiff",
    )
    progress_bar.increase_value(1)

    # SkyrimSELauncher.exe
    check_and_patch(
        base_dir=base_dir,
        checksums=checksums,
        old_backup_dir=backup_dir_17,
        new_backup_dir=backup_dir_15,
        old_file_name="SkyrimSELauncher.exe",
        new_file_name="SkyrimSELauncher.exe",
        old_checksum_key="skyrimselauncher_17.exe",
        new_checksum_key="skyrimselauncher_15.exe",
        patch_file="SkyrimSELauncher_1_7_104_to_1_5_97_patch.bsdiff",
    )
    progress_bar.increase_value(1)

    # Skyrim - Shaders.bsa
    check_and_patch(
        base_dir=base_dir / "data",
        checksums=checksums,
        old_backup_dir=backup_dir_17_data,
        new_backup_dir=backup_dir_15_data,
        old_file_name="Skyrim - Shaders.bsa",
        new_file_name="Skyrim - Shaders.bsa",
        old_checksum_key="shaders_17.bsa",
        new_checksum_key="shaders_16.bsa",
        patch_file="Skyrim - Shaders_1_7_104_to_1_6_1170_patch.bsdiff",
    )
    progress_bar.increase_value(1)

    progress_bar.close()

    messagebox.showinfo(
        "Backup Complete",
        f"A copy of the 1.7.104 files have been backed up to: {backup_dir_17}.\n"
        f"A copy of the 1.5.97 files have been back up to: {backup_dir_15}.\n"
    )

    remove_content_catalogue()

    if messagebox.askyesno(
        "ControlMap.txt",
        "1.7.104 ControlMap.txt is not fully compatible with 1.5.97.\n"
        "Would you like to install the default 1.5.97 control map?"
    ):
        install_controlmap(
            base_dir=base_dir,
        )
        messagebox.showinfo(
            "ControlMap.txt Installation Complete",
            "The default 1.5.97 ControlMap.txt has been installed to\n"
            "\"Data\\Interface\\Controls\\PC\\ControlMap.txt\"."
        )

    if messagebox.askyesno(
        "SKSE 1.5.97 Download",
        "Would you like to download and install SKSE for 1.5.97 now?"
    ):
        download_skse()
        extract_skse_safe(
            base_dir=base_dir,
        )
        messagebox.showinfo(
            "SKSE 1.5.97 Installation Complete",
            f"SKSE 1.5.97 files have been installed. Please launch the game using SKSE_Loader.exe going forward."
        )

    if messagebox.askyesno(
        "Address Library for 1.5.97 and Backported Extended ESL Support",
        "You must install Address Library for 1.5.97 and Backported Extended ESL Support or your game will crash.\n"
        "Install these mods with your mod manager (such as Mod Organizer 2).\n"
        "Would you like to open the Nexus pages now?"
    ):
        webbrowser.open("https://www.nexusmods.com/skyrimspecialedition/mods/32444?tab=files&file_id=795954&nmm=1")
        webbrowser.open("https://www.nexusmods.com/skyrimspecialedition/mods/106441?tab=files&file_id=450251&nmm=1")
        messagebox.showinfo(
            "Address Library for 1.5.97 and Backported Extended ESL Support",
            "Make sure you download and install Address Library for 1.5.97 and Backported Extended ESL Support!\n"
            "Or your game WILL CRASH!",
        )
    messagebox.showinfo(
        "Downgrade Complete",
        "Your Skyrim Special Edition has been downgraded to 1.5.97.",
    )
    messagebox.showinfo(
        "Downgrade Complete",
        "REMEMBER: use 1.5.97 versions of DLL mods and 1.7.104 versions of non-DLL mods.",
    )

if __name__ == "__main__":
    main()
