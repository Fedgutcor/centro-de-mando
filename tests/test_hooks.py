"""Los hooks del plugin, ejecutados como los ejecuta Claude Code.

Según la documentación de hooks («Exec form and shell form»), un hook de forma *shell*
corre con `sh -c` en macOS y Linux y con Git Bash en Windows. Claude Code sustituye antes
`${CLAUDE_PLUGIN_ROOT}` por la ruta del plugin (en Windows con barras normales, `C:/...`),
exporta esa misma variable y le pasa el evento en JSON por la entrada estándar.

Estas pruebas hacen exactamente eso con `hooks/hooks.json`, sin Claude Code, y miran lo que
importa: que el brief llegue al agente y que el aviso llegue al panel. Las demás pruebas
llaman a `main()` con la salida redirigida a un `StringIO`, que no codifica nada; por eso
nunca habrían visto que, en una tubería de Windows, Python escribe en cp1252.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

from centro import estado

RAIZ = Path(__file__).resolve().parent.parent
ES_WINDOWS = os.name == "nt"
SESION = "5e5104aa-4b2f-4c1e-9a0d-7f3e2b8c6d11"


def shell_de_hooks():
    """El shell con que Claude Code correría un hook de forma shell, o None si no hay."""
    if not ES_WINDOWS:
        return ["sh", "-c"]
    # Git Bash está al lado de git.exe. No sirve `which bash`: en Windows suele encontrar
    # primero el bash.exe de WSL, en System32.
    explicito = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")
    if explicito and Path(explicito).is_file():
        return [explicito, "-c"]
    git = shutil.which("git")
    if git:
        for base in Path(git).resolve().parents:
            bash = base / "bin" / "bash.exe"
            if bash.is_file():
                return [str(bash), "-c"]
    return None


def raiz_del_plugin():
    return str(RAIZ).replace("\\", "/") if ES_WINDOWS else str(RAIZ)


def comandos(evento):
    datos = json.loads((RAIZ / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    return [h["command"] for grupo in datos["hooks"][evento] for h in grupo["hooks"]]


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class HooksComoClaudeCode(unittest.TestCase):
    def setUp(self):
        self.shell = shell_de_hooks()
        if self.shell is None:
            # En la CI no se acepta saltarse la prueba: un verde vacío no prueba nada.
            if os.environ.get("CI"):
                self.fail("No encontré Git Bash: así no se pueden probar los hooks en Windows.")
            self.skipTest("Sin Git Bash, Claude Code corre los hooks con PowerShell.")
        self._tmp = tempfile.TemporaryDirectory()
        # Una carpeta con eñe, como la de cualquier estudiante que escribe en español.
        self.proyecto = Path(self._tmp.name).resolve() / "tienda-ñandú"
        self.proyecto.mkdir()
        estado.iniciar(self.proyecto)
        estado.agregar_tarea(self.proyecto, "Validar el correo del formulario")
        # Los agentes escriben flechas y marcas en la bitácora: fuera de cp1252.
        estado.anotar(self.proyecto, "Correo → minúsculas antes de validar ✓", tipo="decision")
        self.env = dict(os.environ)
        self.env["CLAUDE_PLUGIN_ROOT"] = raiz_del_plugin()
        self.env["CLAUDE_PROJECT_DIR"] = str(self.proyecto)
        # Lo que hace una tubería de Windows con Python: escribe en la página de códigos
        # del sistema. Forzarlo aquí reproduce en cualquier sistema lo que pasa en Windows.
        self.env["PYTHONIOENCODING"] = "cp1252"
        self.env.pop("PYTHONUTF8", None)

    def tearDown(self):
        if hasattr(self, "_tmp"):
            self._tmp.cleanup()

    def correr(self, comando, evento, env=None):
        texto = comando.replace("${CLAUDE_PLUGIN_ROOT}", raiz_del_plugin())
        cuerpo = {"session_id": SESION, "hook_event_name": evento, "cwd": str(self.proyecto)}
        return subprocess.run(
            self.shell + [texto],
            input=json.dumps(cuerpo, ensure_ascii=False).encode("utf-8"),
            cwd=self.proyecto, env=env or self.env, capture_output=True, timeout=60,
        )

    def test_al_arrancar_el_brief_llega_al_agente(self):
        brief = comandos("SessionStart")[0]
        r = self.correr(brief, "SessionStart")
        salida = r.stdout.decode("utf-8", "replace")
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertIn("Validar el correo del formulario", salida)
        self.assertIn("Correo → minúsculas antes de validar ✓", salida)

    def test_los_avisos_llegan_al_panel(self):
        puerto = puerto_libre()
        env_panel = dict(self.env, PYTHONPATH=str(RAIZ), PYTHONIOENCODING="utf-8")
        panel = subprocess.Popen(
            [sys.executable, "-u", "-m", "centro", "panel", "--puerto", str(puerto)],
            cwd=self.proyecto, env=env_panel, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        try:
            token = None
            for linea in panel.stdout:
                texto = linea.decode("utf-8", "replace")
                if "?t=" in texto:
                    token = texto.strip().rsplit("?t=", 1)[1]
                    break
            self.assertIsNotNone(token, "el panel no imprimió su dirección")
            env = dict(self.env, CENTRO_PUERTO=str(puerto))
            for evento in ("SessionStart", "UserPromptSubmit", "Stop"):
                for comando in comandos(evento):
                    if comando.endswith(" aviso"):
                        self.assertEqual(self.correr(comando, evento, env=env).returncode, 0)
            with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/estado?t={token}", timeout=5) as r:
                ventanas = json.loads(r.read().decode("utf-8"))["ventanas"]
        finally:
            panel.terminate()
            panel.wait(timeout=10)
            panel.stdout.close()
        self.assertEqual(len(ventanas), 1, ventanas)
        self.assertEqual(ventanas[0]["proyecto"], "tienda-ñandú")
        self.assertEqual(ventanas[0]["estado"], "te_espera")

    def test_si_python3_no_funciona_usa_otro_python(self):
        """En Windows, `python3` suele ser el atajo de la Microsoft Store: existe en el PATH,
        no ejecuta nada y sale con error. El hook tiene que seguir con el Python que sí hay."""
        falsos = Path(self._tmp.name) / "falsos"
        falsos.mkdir()
        real = sys.executable.replace("\\", "/") if ES_WINDOWS else sys.executable
        # Bytes y no write_text(newline=...), que no existe en Python 3.9: sin CRLF en Windows.
        (falsos / "python3").write_bytes(
            b"#!/bin/sh\n"
            b"echo 'Python was not found; run without arguments to install from the Microsoft Store' >&2\n"
            b"exit 49\n")
        (falsos / "python").write_bytes(f'#!/bin/sh\nexec "{real}" "$@"\n'.encode("utf-8"))
        for f in falsos.iterdir():
            f.chmod(0o755)
        env = dict(self.env, PATH=str(falsos) + os.pathsep + self.env.get("PATH", ""))
        r = self.correr(comandos("SessionStart")[0], "SessionStart", env=env)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertIn("Validar el correo del formulario", r.stdout.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
