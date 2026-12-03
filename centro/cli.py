"""`cm`: la línea de comandos del centro de mando.

    cm iniciar                         crea .centro/ en este proyecto
    cm brief                           el estado en pocas líneas (lo lee el agente al arrancar)
    cm tarea agregar "..." [--prioridad alta|media|baja]
    cm tarea lista [--todas]
    cm tarea hecha <id>
    cm anotar "..." [--tipo decision|error|aprendizaje|nota]
    cm panel [--puerto 8642]           sirve el panel para tu celular viejo
    cm aviso                           (lo usa el hook del agente; lee un evento por stdin)
    cm verificar                       revisa que todo esté en su lugar
"""

from __future__ import annotations

import argparse
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Optional

from . import __version__, estado
from .aviso import PUERTO_DEFECTO, desde_stdin
from .brief import armar_brief


def _en_utf8() -> None:
    """Lee y escribe en UTF-8, que es lo que manda y espera Claude Code.

    En una tubería de Windows (así lee Claude Code la salida de un hook), Python usaría la
    página de códigos del sistema, cp1252: una flecha que un agente escribió en la bitácora
    tumbaba el brief, y la eñe de una carpeta llegaba al panel como «Ã±». Con la salida
    redirigida a un StringIO (las pruebas) no hay nada que cambiar.
    """
    for flujo in (sys.stdin, sys.stdout, sys.stderr):
        reconfigurar = getattr(flujo, "reconfigure", None)
        if reconfigurar is not None:
            try:
                reconfigurar(encoding="utf-8")
            except (ValueError, OSError):  # ya se leyó algo: se deja como está
                pass


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cm", description="Centro de mando básico para trabajar con agentes de IA.")
    p.add_argument("--version", action="version", version=f"cm {__version__}")
    sub = p.add_subparsers(dest="comando")

    sub.add_parser("iniciar", help="crea .centro/ en este proyecto")
    sub.add_parser("brief", help="el estado del proyecto en pocas líneas")

    t = sub.add_parser("tarea", help="tareas del proyecto")
    ts = t.add_subparsers(dest="accion")
    ta = ts.add_parser("agregar")
    ta.add_argument("titulo")
    ta.add_argument("--prioridad", default="media", choices=estado.PRIORIDADES)
    tl = ts.add_parser("lista")
    tl.add_argument("--todas", action="store_true")
    th = ts.add_parser("hecha")
    th.add_argument("id")

    a = sub.add_parser("anotar", help="escribe en la bitácora")
    a.add_argument("texto")
    a.add_argument("--tipo", default="nota", choices=estado.TIPOS_NOTA)

    pa = sub.add_parser("panel", help="sirve el panel para el celular")
    pa.add_argument("--puerto", type=int, default=PUERTO_DEFECTO)

    sub.add_parser("aviso", help="(hook) avisa al panel; lee el evento por stdin")
    sub.add_parser("verificar", help="revisa que todo esté en su lugar")
    return p


def _verificar(cwd: Path) -> int:
    """Cada chequeo dice ✓, ✗ o «?» (no se pudo medir). Un «?» no es un ✓."""
    filas = []
    ok = sys.version_info >= (3, 9)
    filas.append(("✓" if ok else "✗", f"Python {sys.version.split()[0]}", "" if ok else "necesitas 3.9 o más"))
    filas.append(("✓", "git instalado", "") if shutil.which("git") else ("✗", "git", "instálalo: https://git-scm.com"))
    proyecto = estado.raiz(cwd)
    filas.append(("✓", f"centro de mando en {proyecto}", "") if proyecto else ("✗", "centro de mando", "corre: cm iniciar"))
    agentes = [n for n in ("claude", "codex", "gemini", "opencode") if shutil.which(n)]
    filas.append(("✓", "agente en el PATH: " + ", ".join(agentes), "") if agentes
                 else ("?", "ningún agente conocido en el PATH", "no es obligatorio para usar cm"))
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PUERTO_DEFECTO}/salud", timeout=1) as r:
            filas.append(("✓", "panel corriendo", "") if r.status == 200 else ("?", "panel", f"respondió {r.status}"))
    except OSError:
        filas.append(("?", "panel apagado", "si lo quieres: cm panel"))
    for marca, que, ayuda in filas:
        print(f"  {marca} {que}" + (f" — {ayuda}" if ayuda else ""))
    return 1 if any(f[0] == "✗" for f in filas) else 0


def main(argv: Optional[list] = None, cwd: Optional[Path] = None) -> int:
    _en_utf8()
    cwd = Path(cwd or Path.cwd())
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse sale con 2 ante un comando desconocido
        return int(exc.code or 0)

    try:
        if args.comando == "iniciar":
            carpeta = estado.iniciar(cwd)
            print(f"Listo: {carpeta}. Siguiente paso: cm tarea agregar \"...\"")
            return 0
        if args.comando == "brief":
            print(armar_brief(cwd))
            return 0
        if args.comando == "aviso":
            return desde_stdin()
        if args.comando == "verificar":
            return _verificar(cwd)

        proyecto = estado.raiz(cwd)
        if proyecto is None:
            print("Este proyecto no tiene centro de mando. Corre: cm iniciar", file=sys.stderr)
            return 1

        if args.comando == "tarea":
            if args.accion == "agregar":
                t = estado.agregar_tarea(proyecto, args.titulo, args.prioridad)
                print(f"Tarea [{t['id']}] agregada: {t['titulo']}")
            elif args.accion == "hecha":
                t = estado.cerrar_tarea(proyecto, args.id)
                print(f"Tarea [{t['id']}] cerrada: {t['titulo']}")
            elif args.accion == "lista":
                lista = estado.tareas(proyecto, todas=args.todas)
                if not lista:
                    print("No hay tareas abiertas.")
                for t in lista:
                    marca = " " if t.get("abierta") else "✓"
                    print(f"{marca} [{t['id']}] {t['prioridad']:<5} {t['titulo']}")
            else:
                parser.parse_args(["tarea", "--help"])
            return 0
        if args.comando == "anotar":
            print(estado.anotar(proyecto, args.texto, args.tipo))
            return 0
        if args.comando == "panel":
            from .panel import puerto_ocupado, servir

            if puerto_ocupado(args.puerto):
                print(f"Error: otro programa ya usa el puerto {args.puerto}. "
                      f"Prueba con: cm panel --puerto {args.puerto + 1} "
                      f"(y exporta CENTRO_PUERTO={args.puerto + 1} para que los avisos lleguen).",
                      file=sys.stderr)
                return 1
            servir(proyecto, args.puerto)
            return 0
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 0 if args.comando is None else 1
