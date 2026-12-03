"""El brief: lo que el agente necesita saber al arrancar, en pocas líneas.

Un agente empieza cada sesión sin recordar nada. El brief le pasa el estado real del
proyecto (rama, cambios sin guardar, tareas, últimas decisiones) para que no tenga que
adivinarlo ni preguntártelo. El hook `SessionStart` lo inyecta solo; en otros agentes,
AGENTS.md les pide correr `cm brief` al empezar.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from . import estado

ELENCO = (
    "Elenco: Hormiga construye (test primero, cambios chicos) · Mapache revisa (con la salida "
    "real, no con «debería funcionar») · Colibrí recibe (lo usa como quien lo va a usar)."
)


def _git(proyecto: Path) -> str:
    try:
        dentro = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"], cwd=proyecto,
            capture_output=True, text=True, timeout=5,
        )
        if dentro.returncode != 0:
            return "Git: esta carpeta no es un repositorio (git init para empezar)."
        # `symbolic-ref` y no `rev-parse HEAD`: en un repo sin commits HEAD todavía no
        # apunta a nada, pero la rama ya tiene nombre.
        rama = subprocess.run(
            ["git", "symbolic-ref", "--short", "-q", "HEAD"], cwd=proyecto,
            capture_output=True, text=True, timeout=5,
        )
        if rama.returncode != 0:
            rama = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"], cwd=proyecto,
                capture_output=True, text=True, timeout=5,
            )  # HEAD separado: se muestra el commit
        cambios = subprocess.run(
            ["git", "status", "--porcelain"], cwd=proyecto,
            capture_output=True, text=True, timeout=5,
        )
        n = len([l for l in cambios.stdout.splitlines() if l.strip()])
        sin_guardar = "sin cambios pendientes" if n == 0 else f"{n} archivo(s) con cambios sin commit"
        return f"Git: rama {rama.stdout.strip()} · {sin_guardar}."
    except (OSError, subprocess.SubprocessError):
        return "Git: no se pudo consultar (¿está instalado?)."


def armar_brief(desde: Path) -> str:
    proyecto = estado.raiz(desde)
    if proyecto is None:
        return (
            "== Centro de mando ==\n"
            "Este proyecto todavía no tiene centro de mando. Corre: cm iniciar"
        )
    lineas = [f"== Centro de mando · {proyecto.name} ==", _git(proyecto)]

    abiertas = estado.tareas(proyecto)
    if abiertas:
        lineas.append(f"Tareas abiertas ({len(abiertas)}):")
        for t in abiertas[:8]:
            lineas.append(f"  [{t['id']}] {t['prioridad']:<5} {t['titulo']}")
        if len(abiertas) > 8:
            lineas.append(f"  … y {len(abiertas) - 8} más (cm tarea lista)")
    else:
        lineas.append("Tareas: no hay tareas abiertas (cm tarea agregar \"...\").")

    notas = estado.ultimas_notas(proyecto, 5)
    if notas:
        lineas.append("Bitácora (últimas):")
        lineas.extend(f"  {n}" for n in notas)
    else:
        lineas.append("Bitácora: vacía todavía (cm anotar \"...\").")

    lineas.append(ELENCO)
    return "\n".join(lineas)
