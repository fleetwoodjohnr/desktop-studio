"""Run under GSK_RENDERER=cairo GDK_BACKEND=x11 xvfb-run -a dbus-run-session -- python3 tests/installed_apps_ui_smoke.py."""
import ctypes
from ctypes.util import find_library
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import Mock, patch

import gi
gi.require_version("GdkX11", "4.0")
from gi.repository import GdkX11, GLib
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop_studio.backend import desktop_entry
from desktop_studio.backend.app_index import AppIndex
from desktop_studio.pages.installed_apps import Adw, Gio, Gtk, InstalledAppsPage


def settle():
    end = time.monotonic() + 0.35
    while time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.003)


def exercise():
    Adw.init()
    x11 = ctypes.CDLL(find_library("X11"))
    xtst = ctypes.CDLL(find_library("Xtst"))
    x11.XOpenDisplay.restype = ctypes.c_void_p
    display = ctypes.c_void_p(x11.XOpenDisplay(None))
    assert display.value, "Run inside Xvfb"
    overlay = Adw.ToastOverlay()
    created = Mock()
    with tempfile.TemporaryDirectory() as tmp, patch.object(desktop_entry, "desktop_dir", return_value=tmp), \
            patch.object(AppIndex, "build_async"), patch.object(overlay, "add_toast") as toast:
        page = InstalledAppsPage(overlay, created)
        # Use a real desktop file for each install mechanism available here.
        apps = page._index._build()
        native = next(a for a in apps if not a.is_flatpak)
        flatpak = next((a for a in apps if a.is_flatpak), None)
        page._index.apps = [a for a in (native, flatpak) if a]
        page._refill()
        overlay.set_child(page)
        window = Gtk.Window(child=overlay, default_width=600, default_height=400)
        window.present()
        settle()
        xid = GdkX11.X11Surface.get_xid(window.get_surface())
        def click(widget):
            ok, rect = widget.compute_bounds(window)
            assert ok
            # Translate client coordinates to the root window.
            x, y, child = ctypes.c_int(), ctypes.c_int(), ctypes.c_ulong()
            root = x11.XDefaultRootWindow(display)
            x11.XTranslateCoordinates(display, xid, root, int(rect.get_x() + rect.get_width()/2),
                                      int(rect.get_y() + rect.get_height()/2),
                                      ctypes.byref(x), ctypes.byref(y), ctypes.byref(child))
            xtst.XTestFakeMotionEvent(display, -1, x.value, y.value, 0)
            xtst.XTestFakeButtonEvent(display, 1, 1, 0)
            xtst.XTestFakeButtonEvent(display, 1, 0, 0)
            x11.XSync(display, False)
            settle()

        for index, app in enumerate(page._index.apps):
            click(page._flow.get_child_at_index(index))
            assert page._selected == app and page._add_button.get_sensitive()
            assert created.call_count == index
            if index == 0:
                click(page._add_button)
            else:
                page._add_button.grab_focus()
                keycode = x11.XKeysymToKeycode(display, 0xff0d)  # Return
                for pressed in (1, 0):
                    xtst.XTestFakeKeyEvent(display, keycode, pressed, 0)
                x11.XSync(display, False)
                settle()
            target = Path(tmp, Path(app.filename).name)
            assert target.is_file() and target.stat().st_mode & 0o100
            assert created.call_count == index + 1
            assert str(target) in toast.call_args.args[0].get_title()
            assert Gio.DesktopAppInfo.new_from_filename(str(target)) is not None
            print("Added", app.name, "(Flatpak)" if app.is_flatpak else "(native)")
        window.destroy()


if __name__ == "__main__":
    exercise()
