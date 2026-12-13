"""Run the DeskHub companion without a console window on Windows."""
import ctypes
import hashlib
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
STOP_FILE = ROOT / ".deskhub-stop"
LOG_FILE = ROOT / "deskhub.log"


def notify(message):
    ctypes.windll.user32.MessageBoxW(None, message, "DeskHub", 0x40)


def main():
    os.chdir(ROOT)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    suffix = hashlib.sha256(str(ROOT).casefold().encode("utf-8")).hexdigest()[:16]
    handle = kernel.CreateMutexW(None, False, "Local\\DeskHub-" + suffix)
    if not handle:
        notify("Could not start the DeskHub background process.")
        return
    if ctypes.get_last_error() == 183:
        kernel.CloseHandle(handle)
        notify("DeskHub is already running in the background.")
        return
    try:
        STOP_FILE.unlink(missing_ok=True)
        with LOG_FILE.open("a", encoding="utf-8", buffering=1, errors="backslashreplace") as log:
            original_stdout, original_stderr = sys.stdout, sys.stderr
            sys.stdout = sys.stderr = log
            try:
                print("DeskHub background session started.", flush=True)
                try:
                    import deskhub
                    deskhub.main(should_stop=STOP_FILE.exists)
                    print("DeskHub background session stopped.", flush=True)
                except Exception:
                    traceback.print_exc(file=log)
                    notify("DeskHub could not start or stopped unexpectedly. Open deskhub.log in the project folder for details. If dependencies are missing, run Start DeskHub.cmd once.")
            finally:
                sys.stdout, sys.stderr = original_stdout, original_stderr
    except OSError as error:
        notify("DeskHub cannot write its log or stop file: " + str(error))
    finally:
        try:
            STOP_FILE.unlink(missing_ok=True)
        except OSError:
            pass
        kernel.CloseHandle(handle)


if __name__ == "__main__":
    main()
