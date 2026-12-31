"""A Ludus-only generic credential for this Windows account on this PC."""
import ctypes as ct
from ctypes import wintypes as w
import getpass
import os
import sys

TARGET = "Ludus Pompeii v3 - OpenAI"
LEGACY = "Ludus Pompeii v2 - OpenAI"
GENERIC = 1
LOCAL_MACHINE = 2
NOT_FOUND = 1168


class Credential(ct.Structure):
    _fields_ = [
        ("Flags", w.DWORD), ("Type", w.DWORD), ("TargetName", w.LPWSTR),
        ("Comment", w.LPWSTR), ("LastWritten", w.FILETIME),
        ("CredentialBlobSize", w.DWORD), ("CredentialBlob", ct.c_void_p),
        ("Persist", w.DWORD), ("AttributeCount", w.DWORD),
        ("Attributes", ct.c_void_p), ("TargetAlias", w.LPWSTR), ("UserName", w.LPWSTR)
    ]


def manager():
    if os.name != "nt":
        raise OSError("Cloud setup requires Windows Credential Manager.")
    api = ct.WinDLL("Advapi32", use_last_error=True)
    api.CredReadW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.POINTER(ct.POINTER(Credential))]
    api.CredWriteW.argtypes = [ct.POINTER(Credential), w.DWORD]
    api.CredDeleteW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]
    api.CredFree.argtypes = [ct.c_void_p]
    api.CredFree.restype = None
    return api


def read():
    return read_target(TARGET) or read_target(LEGACY)


def read_target(target):
    api = manager()
    ptr = ct.POINTER(Credential)()
    if not api.CredReadW(target, GENERIC, 0, ct.byref(ptr)):
        if ct.get_last_error() == NOT_FOUND:
            return None
        raise ct.WinError(ct.get_last_error())
    try:
        return ct.string_at(ptr.contents.CredentialBlob, ptr.contents.CredentialBlobSize).decode("ascii")
    finally:
        api.CredFree(ptr)


def save(key):
    if not (key.startswith("sk-") and 20 <= len(key) <= 2000 and
            all(33 <= ord(c) <= 126 for c in key)):
        raise ValueError("Expected a single secret key starting with sk-. Nothing saved.")
    blob = ct.create_string_buffer(key.encode("ascii"))
    cred = Credential(Type=GENERIC, TargetName=TARGET, UserName="OpenAI",
                      CredentialBlobSize=len(key), CredentialBlob=ct.addressof(blob),
                      Persist=LOCAL_MACHINE)
    if not manager().CredWriteW(ct.byref(cred), 0):
        raise ct.WinError(ct.get_last_error())


def remove():
    if not manager().CredDeleteW(TARGET, GENERIC, 0) and ct.get_last_error() != NOT_FOUND:
        raise ct.WinError(ct.get_last_error())


def setup():
    print("LUDUS   /   OpenAI setup\n")
    print("Your key stays in Windows Credential Manager. This step makes no API requests.")
    print("Get a project key at https://platform.openai.com/api-keys\n")
    if not sys.stdin.isatty():
        raise ValueError("Open Set up OpenAI.cmd directly to enter the key privately.")
    print("V3 uses its own key first, then the v2 key if present. This tool changes only v3.")
    if read_target(TARGET):
        choice = input("Key already saved. Type replace or remove, or press Enter to exit. ").strip().lower()
        if choice == "remove":
            remove()
            print("V3 copy removed. A saved v2 key can still be used. Revoke the key on the OpenAI website if needed.")
            return
        if choice != "replace":
            return
    print("Paste the secret key once. Nothing will appear as you paste.")
    key = getpass.getpass("Press Enter to save, or leave blank to cancel. ").strip()
    if key:
        save(key)
        print("\nSaved. Clear your clipboard. In Ludus, choose Schools > New school.")
        print("The first paid Step checks whether the model accepts your key.")


if __name__ == "__main__":
    try:
        setup()
    except (OSError, EOFError, KeyboardInterrupt):
        print("Setup interrupted or Windows Credential Manager unavailable.")
    except ValueError as exc:
        print(exc)
