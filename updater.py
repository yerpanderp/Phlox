"""Update checker / installer.

Asks GitHub for the newest release of the Phlox repo. If it's newer than this copy, Phlox offers it
on Home. Installing downloads the release zip (only from this repo's own release files), unpacks it
next to the app, and a small helper swaps the files once Phlox has closed, then starts the new one.
Settings live in %APPDATA%, so nothing is lost.

Made by: YerpandDerp and Wynox
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

REPO = "yerpanderp/Phlox"
API = "https://api.github.com/repos/%s/releases/latest" % REPO
ASSET_PREFIX = "https://github.com/%s/releases/download/" % REPO
PAGE = "https://github.com/%s/releases/latest" % REPO
UA = "Phlox-updater"


def parse_version(s):
    """'V1.4' / 'v1.4.1' / 'Phlox V1.5' -> (1, 4, 0) style tuple (missing parts are 0)."""
    nums = [int(x) for x in re.findall(r"\d+", s or "")][:3]
    return tuple(nums + [0] * (3 - len(nums)))


def frozen():
    return bool(getattr(sys, "frozen", False))


def app_dir():
    return os.path.dirname(sys.executable) if frozen() else os.path.dirname(os.path.abspath(__file__))


class Updater:
    """state: idle | checking | latest | available | downloading | ready | error"""

    def __init__(self, current_version):
        self.current = current_version
        self.state = "idle"
        self.latest = None            # dict(tag, name, notes, url, size, page)
        self.progress = 0.0           # 0..1 while downloading
        self.error = None
        self.checked_at = 0.0
        self._bat = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ check
    def check_async(self):
        with self._lock:
            if self.state in ("checking", "downloading", "ready"):
                return
            self.state = "checking"
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            req = urllib.request.Request(API, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode("utf-8"))
            tag = data.get("tag_name") or data.get("name") or ""
            asset = next((a for a in data.get("assets", []) if a.get("name", "").lower().endswith(".zip")
                          and str(a.get("browser_download_url", "")).startswith(ASSET_PREFIX)), None)
            self.latest = dict(tag=tag, name=data.get("name") or tag, notes=data.get("body") or "",
                               url=asset["browser_download_url"] if asset else None,
                               size=int(asset.get("size", 0)) if asset else 0,
                               page=data.get("html_url") or PAGE)
            newer = parse_version(tag) > parse_version(self.current)
            self.state = "available" if newer else "latest"
            self.error = None
        except Exception as ex:                       # offline, GitHub down, no release yet...
            self.state = "error"
            self.error = str(ex)[:120]
        self.checked_at = time.time()

    # ------------------------------------------------------------------ install
    def can_install(self):
        """In-app install only works for the built app (Phlox.exe); from source it opens the page."""
        return frozen() and self.latest is not None and bool(self.latest.get("url"))

    def install_async(self):
        with self._lock:
            if self.state != "available" or not self.can_install():
                return False
            self.state = "downloading"
            self.progress = 0.0
        threading.Thread(target=self._install, daemon=True).start()
        return True

    def _install(self):
        try:
            work = os.path.join(tempfile.gettempdir(), "phlox_update")
            shutil.rmtree(work, ignore_errors=True)
            os.makedirs(work, exist_ok=True)
            zpath = os.path.join(work, "update.zip")
            req = urllib.request.Request(self.latest["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r, open(zpath, "wb") as f:
                total = int(r.headers.get("Content-Length") or self.latest.get("size") or 0)
                got = 0
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        self.progress = min(0.99, got / total)
            new_dir = os.path.join(work, "new")
            with zipfile.ZipFile(zpath) as z:
                bad = z.testzip()
                if bad:
                    raise RuntimeError("download is damaged (%s)" % bad)
                for n in z.namelist():                # never write outside the folder
                    if n.startswith("/") or ".." in n.replace("\\", "/").split("/"):
                        raise RuntimeError("unexpected file in update: " + n)
                z.extractall(new_dir)
            src = None                                # the folder in the zip that holds Phlox.exe
            for root, _dirs, files in os.walk(new_dir):
                if "Phlox.exe" in files and os.path.isdir(os.path.join(root, "_internal")):
                    src = root
                    break
            if src is None:
                raise RuntimeError("the update zip has no Phlox.exe + _internal")
            self._bat = self._write_helper(work, src, app_dir())
            self.progress = 1.0
            self.state = "ready"
        except Exception as ex:
            self.state = "error"
            self.error = "update failed: " + str(ex)[:120]

    @staticmethod
    def _write_helper(work, src, dst):
        """A tiny batch file that waits for Phlox to close, swaps the files and starts it again.
        _internal is mirrored (old library files removed); Phlox.exe and loose files are copied over.
        reports / recordings next to the app are left alone."""
        pid = os.getpid()
        bat = os.path.join(work, "apply_update.bat")
        lines = [
            "@echo off",
            ":wait",
            'tasklist /FI "PID eq %d" 2>nul | find "%d" >nul && (timeout /t 1 /nobreak >nul & goto wait)' % (pid, pid),
            'robocopy "%s\\_internal" "%s\\_internal" /MIR /R:5 /W:1 /NFL /NDL /NJH /NJS /NP >nul' % (src, dst),
            'robocopy "%s" "%s" /XD _internal /R:5 /W:1 /NFL /NDL /NJH /NJS /NP >nul' % (src, dst),
            'start "" "%s\\Phlox.exe"' % dst,
            'cd /d "%TEMP%"',
            'rmdir /s /q "%s" >nul 2>nul' % work,
        ]
        with open(bat, "w", encoding="utf-8") as f:
            f.write("\r\n".join(lines) + "\r\n")
        return bat

    def launch_helper(self):
        """Start the swap helper (hidden). The caller must close Phlox straight after."""
        if self.state != "ready" or not self._bat:
            return False
        flags = 0x08000000 | 0x00000008                # CREATE_NO_WINDOW | DETACHED_PROCESS
        subprocess.Popen(["cmd", "/c", self._bat], creationflags=flags, close_fds=True)
        return True
