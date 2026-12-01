"""Create an isolated environment, build local assets, and run the application.

This helper works on Windows, macOS and Linux. Run it with Python 3.11+.
First setup downloads dependencies; the running application needs no network.
"""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
import venv
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def command(args, cwd=ROOT):
    print("\n> " + " ".join(map(str, args)), flush=True)
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def fingerprint(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def changed(stamp, value):
    return not stamp.exists() or stamp.read_text().strip() != value


def prepare(force=False):
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 or newer is required. Install Python, then try again.")
    node = shutil.which("node")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not node or not npm:
        raise RuntimeError("Node.js and npm are required. Install Node.js 22 LTS (22.12+) or 24 LTS and reopen this terminal.")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    major, minor = [int(v) for v in version.removeprefix("v").split(".")[:2]]
    if not ((major == 20 and minor >= 19) or (major == 22 and minor >= 12) or major >= 23):
        raise RuntimeError(f"Node.js {version} is too old; use Node.js 22.12+ or 24 LTS.")

    if not PYTHON.exists():
        print("Creating .venv ...", flush=True)
        venv.EnvBuilder(with_pip=True).create(ENV)
    requirements = ROOT / "backend" / "requirements.txt"
    dependency_key = fingerprint([requirements])
    py_stamp = ENV / ".nearby-dependencies"
    if force or changed(py_stamp, dependency_key):
        command([PYTHON, "-m", "pip", "install", "-r", requirements])
        py_stamp.write_text(dependency_key)

    dependency_files = [FRONTEND / "package.json", FRONTEND / "package-lock.json"]
    node_key = fingerprint(dependency_files)
    node_stamp = FRONTEND / "node_modules" / ".nearby-dependencies"
    if force or changed(node_stamp, node_key):
        command([npm, "ci", "--no-audit", "--no-fund"], cwd=FRONTEND)
        node_stamp.write_text(node_key)

    sources = dependency_files + [FRONTEND / "index.html", FRONTEND / "vite.config.js"]
    sources += [p for folder in ("src", "public") for p in (FRONTEND / folder).rglob("*") if p.is_file()]
    source_key = fingerprint(sources)
    build_stamp = FRONTEND / "dist" / ".nearby-build"
    if force or not (FRONTEND / "dist" / "index.html").exists() or changed(build_stamp, source_key):
        command([npm, "run", "build"], cwd=FRONTEND)
        build_stamp.write_text(source_key)


def open_when_ready(port):
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                webbrowser.open(f"http://127.0.0.1:{port}")
                return
        except OSError:
            time.sleep(0.2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true", help="Install dependencies and build, then exit")
    parser.add_argument("--rebuild", action="store_true", help="Reinstall locked dependencies and rebuild assets")
    parser.add_argument("--open", action="store_true", help="Open the browser when the local server is ready")
    parser.add_argument("--port", type=int, default=8000, help="Local server port (default 8000)")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    try:
        prepare(args.rebuild)
        if args.setup_only:
            print("\nSetup complete. Run start.bat / ./start.sh to start Nearby Deals.")
            return
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", args.port))
            except OSError:
                raise RuntimeError(f"Port {args.port} is already in use. Stop the previous server or pass --port 8001.")
        print(f"\nNearby Deals: http://127.0.0.1:{args.port}\nAdmin: http://127.0.0.1:{args.port}/admin\nPress Ctrl+C to stop.\n", flush=True)
        if args.open:
            threading.Thread(target=open_when_ready, args=(args.port,), daemon=True).start()
        command([PYTHON, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", str(args.port), "--no-access-log"])
    except KeyboardInterrupt:
        print("\nServer stopped. Your local data has been kept.")
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"\nStartup failed: {error}\nCheck Python/Node versions and network access for the first install; see README.md.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
