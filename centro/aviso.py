"""El aviso: cada ventana del agente le cuenta al panel qué está haciendo.

Claude Code ejecuta un *hook* en momentos clave (al arrancar, al recibir tu mensaje, al
terminar su turno, al cerrar) y le pasa por la entrada estándar un JSON con el evento.
Este módulo resume ese JSON y lo manda al panel que corre en tu computador.

**Qué NO sale:** ni tu mensaje, ni la respuesta del agente, ni rutas de tu disco. Sólo el
tipo de evento, 8 letras de la sesión y el nombre de la carpeta del proyecto.

**Falla abierto:** si el panel no está corriendo, el aviso se pierde en silencio. Un hook
que se cuelga o imprime cosas estropea la sesión del agente; uno que no avisa, no.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import PurePath
from typing import Optional

EVENTOS = ("SessionStart", "UserPromptSubmit", "Stop", "Notification", "SessionEnd")
PUERTO_DEFECTO = 8642


def resumir(evento: dict) -> Optional[dict]:
    """Lo único que se envía. None = no se envía nada."""
    if not isinstance(evento, dict):
        return None
    nombre = evento.get("hook_event_name")
    sesion = evento.get("session_id")
    if nombre not in EVENTOS or not isinstance(sesion, str) or not sesion:
        return None
    fondo = evento.get("background_tasks")
    resumen = {
        "evento": nombre,
        "sesion": sesion[:8],
        "proyecto": PurePath(str(evento.get("cwd") or "?")).name or "?",
        "fondo": len(fondo) if isinstance(fondo, list) else 0,
    }
    if nombre == "Notification" and evento.get("notification_type"):
        resumen["tipo"] = str(evento["notification_type"])
    return resumen


def enviar(resumen: dict, puerto: int) -> None:
    req = urllib.request.Request(
        f"http://127.0.0.1:{puerto}/api/evento",
        data=json.dumps(resumen).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2):
        pass


def desde_stdin() -> int:
    """Punto de entrada del hook: lee el evento, avisa y sale 0 pase lo que pase."""
    try:
        resumen = resumir(json.load(sys.stdin))
        if resumen is not None:
            enviar(resumen, int(os.environ.get("CENTRO_PUERTO", PUERTO_DEFECTO)))
    except Exception:  # noqa: BLE001 — falla abierto
        pass
    return 0
