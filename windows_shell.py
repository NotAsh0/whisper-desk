"""Windows taskbar identity and per-user Start menu shortcut setup."""

import ctypes as ct
from contextlib import contextmanager
from functools import partial
import hashlib
from pathlib import Path
from subprocess import list2cmdline
import sys
from tempfile import TemporaryDirectory
from uuid import UUID


APP_DIR = Path(__file__).resolve().parent
APP_NAME = "Whisper Desk"


def app_id():
    directory = str(APP_DIR).casefold().encode("utf-8")
    return "NotAsh0.WhisperDesk.Install" + hashlib.sha256(directory).hexdigest()[:16]


def configure_app_identity():
    # Keep an explicit identity supplied by an existing launcher.
    existing = ct.c_void_p()
    if ct.windll.shell32.GetCurrentProcessExplicitAppUserModelID(ct.byref(existing)) == 0:
        ct.windll.ole32.CoTaskMemFree(existing)
        return
    ct.OleDLL("shell32").SetCurrentProcessExplicitAppUserModelID(ct.c_wchar_p(app_id()))


def _guid(value):
    return (ct.c_ubyte * 16).from_buffer_copy(UUID(value).bytes_le)


class _PropertyKey(ct.Structure):
    _fields_ = [("format_id", ct.c_ubyte * 16), ("property_id", ct.c_ulong)]


class _StringPropVariant(ct.Structure):
    # VT_LPWSTR in the PROPVARIANT union. The union reserves two pointer slots.
    _fields_ = [
        ("type", ct.c_ushort),
        ("reserved", ct.c_ushort * 3),
        ("text", ct.c_wchar_p),
        ("unused", ct.c_void_p),
    ]


def _com_method(interface, slot, result, *types):
    vtable = ct.cast(interface, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
    return partial(ct.WINFUNCTYPE(result, ct.c_void_p, *types)(vtable[slot]), interface)


@contextmanager
def _query_interface(source, iid):
    interface = ct.c_void_p()
    _com_method(source, 0, ct.HRESULT, ct.c_void_p, ct.c_void_p)(
        ct.byref(_guid(iid)), ct.byref(interface)
    )
    try:
        yield interface
    finally:
        _com_method(interface, 2, ct.c_ulong)()  # IUnknown::Release


def _write_shortcut(path, pythonw):
    ole32 = ct.OleDLL("ole32")
    ole32.CoInitialize(None)
    try:
        link = ct.c_void_p()
        clsid = _guid("00021401-0000-0000-C000-000000000046")  # CLSID_ShellLink
        iid = _guid("000214F9-0000-0000-C000-000000000046")  # IID_IShellLinkW
        ole32.CoCreateInstance(ct.byref(clsid), None, 1, ct.byref(iid), ct.byref(link))
        try:
            _com_method(link, 20, ct.HRESULT, ct.c_wchar_p)(str(pythonw))  # SetPath
            _com_method(link, 11, ct.HRESULT, ct.c_wchar_p)(
                list2cmdline(["-B", str(APP_DIR / "desk.py")])
            )  # SetArguments
            _com_method(link, 9, ct.HRESULT, ct.c_wchar_p)(str(APP_DIR))  # SetWorkingDirectory
            _com_method(link, 17, ct.HRESULT, ct.c_wchar_p, ct.c_int)(
                str(APP_DIR / "whisper-desk.ico"), 0
            )  # SetIconLocation

            with _query_interface(link, "886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99") as properties:
                key = _PropertyKey(_guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), 5)
                value = _StringPropVariant(31, text=app_id())
                _com_method(properties, 6, ct.HRESULT, ct.c_void_p, ct.c_void_p)(
                    ct.byref(key), ct.byref(value)
                )  # IPropertyStore::SetValue
                _com_method(properties, 7, ct.HRESULT)()  # IPropertyStore::Commit

            with _query_interface(link, "0000010B-0000-0000-C000-000000000046") as file:
                _com_method(file, 6, ct.HRESULT, ct.c_wchar_p, ct.c_int)(
                    str(path), 1
                )  # IPersistFile::Save
        finally:
            _com_method(link, 2, ct.c_ulong)()
    finally:
        ct.windll.ole32.CoUninitialize()


def _programs_directory():
    programs_id = _guid("A77F5D77-2E2B-44C3-A6A2-ABA601054A51")  # FOLDERID_Programs
    path = ct.c_wchar_p()
    try:
        ct.OleDLL("shell32").SHGetKnownFolderPath(ct.byref(programs_id), 0, None, ct.byref(path))
        return Path(path.value)
    finally:
        ct.windll.ole32.CoTaskMemFree(path)


def install_shortcut():
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.is_file():
        raise FileNotFoundError(pythonw)
    programs = _programs_directory()
    programs.mkdir(parents=True, exist_ok=True)
    shortcut = programs / f"{APP_NAME}.lnk"
    with TemporaryDirectory(dir=programs) as temp:
        staged = Path(temp) / shortcut.name
        _write_shortcut(staged, pythonw)
        staged.replace(shortcut)
    return shortcut


if __name__ == "__main__":
    try:
        shortcut = install_shortcut()
    except OSError as error:
        sys.exit(f"Could not create the Whisper Desk shortcut: {error}")
    print(f"Created {shortcut}")
    print("Find Whisper Desk in Start, right-click it and choose Pin to taskbar.")
