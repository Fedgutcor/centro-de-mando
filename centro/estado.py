"""El estado del proyecto: tareas y bitácora, en archivos que tú y el agente pueden leer.

Vive en `.centro/` dentro de tu proyecto:

- `tareas.json`: lo que falta hacer, con prioridad.
- `bitacora.md`: lo que se decidió, se aprendió o salió mal. Es la memoria entre sesiones:
  el agente no recuerda la conversación de ayer, pero sí puede leer este archivo.

Son archivos de texto a propósito: se ven en `git diff`, se versionan y no necesitan base
de datos ni cuenta en ningún servicio.
"""

from __future__ import annotations

import json
import secrets
from datetime import datetime
from pathlib import Path
from typing import Optional

CARPETA = ".centro"
PRIORIDADES = ("alta", "media", "baja")
TIPOS_NOTA = ("decision", "error", "aprendizaje", "nota")

_CABECERA_BITACORA = (
    "# Bitácora\n\n"
    "Lo que se decidió, se aprendió o salió mal, con fecha. Lo escriben tú y el agente "
    "(`cm anotar`). Una línea por entrada.\n\n"
)


def raiz(desde: Path) -> Optional[Path]:
    """La carpeta del proyecto que tiene `.centro/`, subiendo desde `desde`. None si no hay."""
    actual = Path(desde).resolve()
    for carpeta in (actual, *actual.parents):
        if (carpeta / CARPETA).is_dir():
            return carpeta
    return None


def iniciar(proyecto: Path) -> Path:
    """Crea `.centro/` si falta. Nunca borra lo que ya existe."""
    carpeta = Path(proyecto) / CARPETA
    carpeta.mkdir(parents=True, exist_ok=True)
    tareas_json = carpeta / "tareas.json"
    if not tareas_json.exists():
        tareas_json.write_text("[]\n", encoding="utf-8")
    bitacora = carpeta / "bitacora.md"
    if not bitacora.exists():
        bitacora.write_text(_CABECERA_BITACORA, encoding="utf-8")
    return carpeta


def _ruta(proyecto: Path, nombre: str) -> Path:
    base = raiz(proyecto)
    if base is None:
        raise FileNotFoundError("Este proyecto no tiene centro de mando. Corre: cm iniciar")
    return base / CARPETA / nombre


def _leer_tareas(proyecto: Path) -> list:
    return json.loads(_ruta(proyecto, "tareas.json").read_text(encoding="utf-8"))


def _guardar_tareas(proyecto: Path, lista: list) -> None:
    ruta = _ruta(proyecto, "tareas.json")
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(lista, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporal.replace(ruta)  # se reemplaza de una vez: nunca queda un archivo a medio escribir


def agregar_tarea(proyecto: Path, titulo: str, prioridad: str = "media") -> dict:
    if prioridad not in PRIORIDADES:
        raise ValueError(f"prioridad debe ser una de {', '.join(PRIORIDADES)}")
    titulo = titulo.strip()
    if not titulo:
        raise ValueError("la tarea necesita un título")
    lista = _leer_tareas(proyecto)
    usados = {t["id"] for t in lista}
    nuevo = secrets.token_hex(2)
    while nuevo in usados:
        nuevo = secrets.token_hex(2)
    tarea = {
        "id": nuevo,
        "titulo": titulo,
        "prioridad": prioridad,
        "abierta": True,
        "creada": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    lista.append(tarea)
    _guardar_tareas(proyecto, lista)
    return tarea


def tareas(proyecto: Path, todas: bool = False) -> list:
    lista = _leer_tareas(proyecto)
    if not todas:
        lista = [t for t in lista if t.get("abierta")]
    orden = {p: i for i, p in enumerate(PRIORIDADES)}
    return sorted(lista, key=lambda t: orden.get(t.get("prioridad"), 9))


def cerrar_tarea(proyecto: Path, id_tarea: str) -> dict:
    lista = _leer_tareas(proyecto)
    for t in lista:
        if t["id"] == id_tarea:
            t["abierta"] = False
            t["cerrada"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            _guardar_tareas(proyecto, lista)
            return t
    raise KeyError(f"no hay una tarea con id {id_tarea}")


def anotar(proyecto: Path, texto: str, tipo: str = "nota") -> str:
    if tipo not in TIPOS_NOTA:
        raise ValueError(f"tipo debe ser uno de {', '.join(TIPOS_NOTA)}")
    linea = f"- {datetime.now().strftime('%Y-%m-%d %H:%M')} · {tipo} · {' '.join(texto.split())}"
    with _ruta(proyecto, "bitacora.md").open("a", encoding="utf-8") as f:
        f.write(linea + "\n")
    return linea


def ultimas_notas(proyecto: Path, cuantas: int = 5) -> list:
    lineas = _ruta(proyecto, "bitacora.md").read_text(encoding="utf-8").splitlines()
    notas = [l[2:] for l in lineas if l.startswith("- ")]
    return notas[-cuantas:] if cuantas > 0 else []
