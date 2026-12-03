"""El panel: tu celular o tablet vieja muestra qué ventana del agente te espera.

Idea tomada de PhoneBox (github.com/ersinkoc/phonebox, licencia MIT), que convierte un
Android viejo en panel de escritorio. Aquí es la versión mínima, para aprender cómo
funciona: un servidor de la biblioteca estándar de Python y una página en JavaScript de
2013, para que abra hasta en un Android de hace diez años.

**Cadena:** el agente dispara un hook → `cm aviso` resume el evento → POST a
`127.0.0.1:<puerto>/api/evento` → este servidor guarda el estado en memoria → el celular
pide `/api/estado?t=<token>` cada 10 s y lo pinta.

**Seguridad básica, explicada:**
- Los avisos sólo se aceptan desde este mismo computador (127.0.0.1): nadie en la red
  puede inventarte ventanas.
- Para VER el panel hace falta el token que se imprime al arrancar. Sin él, 401.
- Es HTTP sin cifrar: úsalo en la red de tu casa o del salón, no en una red pública.
- El panel sólo muestra. No aprueba permisos ni ejecuta nada.
"""

from __future__ import annotations

import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn
from typing import Callable, Optional
from urllib.parse import parse_qs, urlparse

from . import estado

ESTADO_POR_EVENTO = {
    "SessionStart": "abierta",
    "UserPromptSubmit": "trabajando",
    "Stop": "te_espera",
    "Notification": "te_espera",
    "SessionEnd": "cerrada",
}
PRIORIDAD = {"te_espera": 0, "trabajando": 1, "fondo": 2, "abierta": 3, "cerrada": 4}
LOCALES = ("127.0.0.1", "::1")


class RegistroVentanas:
    """Una entrada por sesión del agente; el estado sale del último evento."""

    def __init__(self, reloj: Callable[[], float] = time.time, maximo: int = 30,
                 ttl_cerrada: int = 600, ttl_muda: int = 12 * 3600):
        self._reloj = reloj
        self._maximo = maximo
        self._ttl_cerrada = ttl_cerrada
        self._ttl_muda = ttl_muda
        self._ventanas: dict = {}
        self._lock = threading.Lock()

    def registrar(self, datos: dict) -> dict:
        evento = datos.get("evento") if isinstance(datos, dict) else None
        if evento not in ESTADO_POR_EVENTO:
            raise ValueError("evento desconocido")
        sesion = str(datos.get("sesion") or "")[:16]
        if not sesion:
            raise ValueError("falta la sesión")
        nuevo = ESTADO_POR_EVENTO[evento]
        try:
            fondo = int(datos.get("fondo") or 0)
        except (TypeError, ValueError):
            fondo = 0
        if evento == "Stop" and fondo > 0:
            nuevo = "fondo"  # terminó su turno, pero dejó trabajo corriendo
        ahora = self._reloj()
        with self._lock:
            previa = self._ventanas.get(sesion)
            desde = previa["desde"] if previa and previa["estado"] == nuevo else ahora
            # Sólo se guardan estos campos, recortados: el resto del cuerpo se descarta.
            self._ventanas[sesion] = {
                "sesion": sesion,
                "proyecto": str(datos.get("proyecto") or "?")[:60],
                "estado": nuevo,
                "desde": desde,
                "visto": ahora,
            }
            self._podar(ahora)
            return self._publica(self._ventanas[sesion], ahora)

    def listar(self) -> list:
        ahora = self._reloj()
        with self._lock:
            self._podar(ahora)
            vivas = [self._publica(v, ahora) for v in self._ventanas.values()]
        vivas.sort(key=lambda v: (PRIORIDAD.get(v["estado"], 9), -v["segundos"]))
        return vivas

    def _podar(self, ahora: float) -> None:
        for sesion, v in list(self._ventanas.items()):
            vieja = ahora - v["visto"]
            if (v["estado"] == "cerrada" and vieja > self._ttl_cerrada) or vieja > self._ttl_muda:
                del self._ventanas[sesion]
        while len(self._ventanas) > self._maximo:
            mas_vieja = min(self._ventanas.values(), key=lambda v: v["visto"])
            del self._ventanas[mas_vieja["sesion"]]

    @staticmethod
    def _publica(v: dict, ahora: float) -> dict:
        return {"sesion": v["sesion"], "proyecto": v["proyecto"], "estado": v["estado"],
                "segundos": int(ahora - v["desde"])}


def _json(datos, codigo: int = 200):
    return codigo, "application/json; charset=utf-8", json.dumps(datos, ensure_ascii=False).encode("utf-8")


class AppPanel:
    """Las rutas, sin sockets: así se prueban de verdad."""

    def __init__(self, proyecto: Path, token: str):
        self.proyecto = proyecto
        self.token = token
        self.ventanas = RegistroVentanas()

    def get(self, ruta: str, token: Optional[str]):
        camino = urlparse(ruta).path
        if camino == "/salud":
            return 200, "text/plain; charset=utf-8", b"ok"
        if not token or not secrets.compare_digest(token, self.token):
            return 401, "text/plain; charset=utf-8", "Falta el token. Usa la dirección que imprimió cm panel.".encode("utf-8")
        if camino in ("/", "/index.html"):
            return 200, "text/html; charset=utf-8", (Path(__file__).parent / "panel.html").read_bytes()
        if camino == "/api/estado":
            try:
                tareas = estado.tareas(self.proyecto)[:10]
                notas = estado.ultimas_notas(self.proyecto, 3)
            except FileNotFoundError:
                tareas, notas = [], []
            return _json({"proyecto": self.proyecto.name, "ventanas": self.ventanas.listar(),
                          "tareas": tareas, "notas": notas})
        return 404, "text/plain; charset=utf-8", b"no encontrado"

    def post(self, ruta: str, cuerpo: bytes, ip: str):
        if urlparse(ruta).path != "/api/evento":
            return 404, "text/plain; charset=utf-8", b"no encontrado"
        if ip not in LOCALES:
            return _json({"error": "los avisos sólo se aceptan desde este computador"}, 403)
        try:
            return _json({"ok": True, "ventana": self.ventanas.registrar(json.loads(cuerpo or b"{}"))})
        except (ValueError, TypeError) as exc:
            return _json({"error": str(exc)}, 400)


def ip_local() -> str:
    """La IP de este computador en la red local (no envía nada: UDP no conecta)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def puerto_ocupado(puerto: int) -> bool:
    """¿Otro programa ya escucha en este puerto?

    Hace falta preguntarlo: en macOS, si alguien escucha en 127.0.0.1:<puerto>, el panel
    igual puede abrir 0.0.0.0:<puerto> y arrancar «bien». Entonces los avisos del agente,
    que van a 127.0.0.1, le llegan al OTRO programa y el panel queda mudo sin decir por qué.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", puerto)) == 0
    finally:
        s.close()


class _Servidor(ThreadingMixIn, HTTPServer):
    daemon_threads = True


def servir(proyecto: Path, puerto: int, token: Optional[str] = None) -> None:
    app = AppPanel(proyecto, token or secrets.token_hex(4))

    class Manejador(BaseHTTPRequestHandler):
        def _responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_GET(self):  # noqa: N802
            token = (parse_qs(urlparse(self.path).query).get("t") or [None])[0]
            self._responder(*app.get(self.path, token))

        def do_POST(self):  # noqa: N802
            largo = min(int(self.headers.get("Content-Length") or 0), 10_000)
            self._responder(*app.post(self.path, self.rfile.read(largo), self.client_address[0]))

        def log_message(self, *args):
            pass

    servidor = _Servidor(("0.0.0.0", puerto), Manejador)
    print(f"Panel del centro de mando · proyecto {proyecto.name}", flush=True)
    print(f"  En este computador:   http://127.0.0.1:{puerto}/?t={app.token}", flush=True)
    print(f"  En tu celular (misma red Wi-Fi):  http://{ip_local()}:{puerto}/?t={app.token}", flush=True)
    print("  Ctrl+C para detenerlo.", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nPanel detenido.")
