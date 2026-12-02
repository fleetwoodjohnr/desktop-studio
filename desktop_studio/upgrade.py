"""Adopt the pre-RPM installation once, in the user's own session."""
import fcntl
import os
from pathlib import Path
import shutil
import subprocess

from gi.repository import Gio, GLib


def _systemctl(*args):
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True)


def _adopt(root):
    """Move the old directory, keeping absolute paths in profiles and venvs valid."""
    old, new = root / "desktop-forge", root / "desktop-studio"
    root.mkdir(parents=True, exist_ok=True)
    if old.is_dir() and not old.is_symlink():
        if not new.exists():
            old.rename(new)
            old.symlink_to(new.name)
        else:
            for child in old.iterdir():
                dest = new / child.name
                if not dest.exists() and not dest.is_symlink():
                    child.rename(dest)
                    child.symlink_to(dest)
            # Existing Studio data wins. Preserve every legacy file on conflict.
            return
    new.mkdir(mode=0o700, exist_ok=True)


def prepare():
    config = Path(GLib.get_user_config_dir())
    data = Path(GLib.get_user_data_dir())
    marker = config / "desktop-studio" / ".upgraded-0.1"
    if marker.exists():
        return
    config.mkdir(parents=True, exist_ok=True)
    with (config / ".desktop-studio-upgrade.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if marker.exists():
            return
        units = config / "systemd/user"
        legacy = [name for name in ("desktop-forged", "desktop-forge-clive", "desktop-forge-ollama")
                  if (units / (name + ".service")).is_file()]
        available = shutil.which("systemctl") and _systemctl("show-environment").returncode == 0
        if legacy and not available:
            raise RuntimeError("Sign into your graphical session to upgrade Desktop Forge services.")
        for name in legacy:
            result = _systemctl("disable", "--now", name + ".service")
            if result.returncode:
                raise RuntimeError(result.stderr.strip())

        for root in (config, data):
            _adopt(root)

        # Keep the configured Ollama binary, model storage, and service options.
        if "desktop-forge-ollama" in legacy:
            new = units / "desktop-studio-ollama.service"
            if not new.exists():
                shutil.copy2(units / "desktop-forge-ollama.service", new)
            _systemctl("daemon-reload")
            _systemctl("enable", "--now", new.name).check_returncode()
        if "desktop-forge-clive" in legacy:
            _systemctl("enable", "--now", "desktop-studio-clive.service").check_returncode()

        # Switch just our UUID and preserve the order and state of other extensions.
        schema = Gio.SettingsSchemaSource.get_default().lookup("org.gnome.shell", True)
        if schema:
            settings = Gio.Settings.new_full(schema, None, None)
            for key in ("enabled-extensions", "disabled-extensions"):
                ids = settings.get_strv(key)
                if "desktop-forge@jrf.local" in ids:
                    ids = ["desktop-studio@jrf.local" if i == "desktop-forge@jrf.local" else i for i in ids]
                    settings.set_strv(key, list(dict.fromkeys(ids)))
            Gio.Settings.sync()

        for name in legacy:
            (units / (name + ".service")).unlink(missing_ok=True)
        for path in (data / "applications/org.jrf.DesktopForge.desktop",
                     data / "icons/hicolor/scalable/apps/org.jrf.DesktopForge.svg",
                     *(Path.home() / ".local/bin" / n for n in
                       ("desktop-forge", "desktop-forged", "desktop-forge-clive"))):
            if path.is_symlink():
                path.unlink()
        old_bus = data / "dbus-1/services/org.jrf.DesktopForge.Clive.service"
        if old_bus.exists() and "desktop-forge-clive" in old_bus.read_text():
            old_bus.unlink()
        if available:
            _systemctl("daemon-reload")
            _systemctl("enable", "--now", "desktop-studiod.service")
        marker.touch(mode=0o600)
