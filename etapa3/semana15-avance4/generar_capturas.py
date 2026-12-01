"""Capture screenshots of the Avance #4 MVP with headless Microsoft Edge.

Usage (from the repo root): venv/Scripts/python.exe etapa3/semana15-avance4/generar_capturas.py

The script starts the MVP on a temporary SQLite database outside the repository, loads
simulated readings (microcontrolador/simulador.py, seed 7), runs the automatic RF-13 checks
and captures the history page and the RF-13 evaluation page into capturas/.
The server is stopped through its own process handle and the temporary folder is removed.
If Microsoft Edge is not found, the screenshots are skipped.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MVP = HERE / "mvp"
SIMULADOR = HERE / "microcontrolador" / "simulador.py"
CAPTURAS = HERE / "capturas"
EDGE_CANDIDATOS = (
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
)
PAGINAS = (
    ("/", "01_registro_historico.png"),
    ("/static/evaluacion.html", "02_evaluacion_rf13.png"),
)
# Starts the Flask app in this process, reading BOOKVERSE_DB from the environment.
CODIGO_SERVIDOR = (
    "import sys; sys.path.insert(0, sys.argv[1]); from app import create_app; "
    "create_app().run(host='127.0.0.1', port=int(sys.argv[2]), debug=False)"
)


def puerto_libre():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def esperar_servidor(base, proceso, intentos=100):
    for _ in range(intentos):
        if proceso.poll() is not None:
            raise RuntimeError("El servidor terminó antes de responder.")
        try:
            with urllib.request.urlopen(base + "/api/sucursales", timeout=1):
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("El servidor no respondió a tiempo.")


def pedir(url, metodo="GET"):
    peticion = urllib.request.Request(url, method=metodo)
    with urllib.request.urlopen(peticion, timeout=60) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def buscar_edge():
    for candidato in EDGE_CANDIDATOS:
        if Path(candidato).exists():
            return candidato
    return None


def capturar(edge, url, destino, perfil):
    """Headless Edge screenshot. Returns True when the PNG was written."""
    comando = [
        edge,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        f"--user-data-dir={perfil}",
        "--window-size=1366,1800",
        "--virtual-time-budget=5000",
        f"--screenshot={destino}",
        url,
    ]
    try:
        subprocess.run(comando, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return False
    return destino.exists()


def main():
    edge = buscar_edge()
    tmp = Path(tempfile.mkdtemp(prefix="bookverse_capturas_"))
    puerto = puerto_libre()
    base = f"http://127.0.0.1:{puerto}"
    servidor = None
    try:
        entorno = dict(os.environ, BOOKVERSE_DB=str(tmp / "capturas.db"))
        servidor = subprocess.Popen(
            [sys.executable, "-c", CODIGO_SERVIDOR, str(MVP), str(puerto)],
            cwd=str(MVP), env=entorno,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        esperar_servidor(base, servidor)

        simulacion = subprocess.run(
            [sys.executable, str(SIMULADOR), "--url", base, "--ciclos", "24", "--seed", "7"],
            capture_output=True, text=True, encoding="utf-8", timeout=600,
        )
        print(simulacion.stdout.strip())
        if simulacion.returncode != 0:
            raise RuntimeError(f"El simulador falló: {simulacion.stderr.strip()}")

        automaticas = pedir(base + "/api/pruebas/automaticas", metodo="POST")
        print(f"Resumen RF-13 tras pruebas automáticas: {automaticas}")

        if edge is None:
            print("[AVISO] Microsoft Edge no está instalado en las rutas conocidas: se omiten las capturas.")
            return
        CAPTURAS.mkdir(exist_ok=True)
        for ruta, nombre in PAGINAS:
            destino = CAPTURAS / nombre
            ok = capturar(edge, base + ruta, destino, tmp / "edge-perfil")
            print(f"{'[OK]' if ok else '[AVISO]'} {destino}")
    finally:
        if servidor is not None and servidor.poll() is None:
            servidor.terminate()
            servidor.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
        print("Servidor detenido y carpeta temporal eliminada.")


if __name__ == "__main__":
    main()
