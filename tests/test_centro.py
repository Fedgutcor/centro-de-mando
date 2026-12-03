"""Tests del centro de mando. Sólo biblioteca estándar: `python3 -m unittest`.

Están escritos ANTES del código (rojo → verde). Cada clase prueba una pieza como se USA,
no por dentro: el estado en disco, lo que imprime el brief, lo que sale de un aviso y lo
que responde el panel.
"""

import io
import json
import re
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from centro import estado
from centro.aviso import resumir
from centro.brief import armar_brief
from centro.cli import main
from centro.panel import AppPanel, RegistroVentanas

RAIZ = Path(__file__).resolve().parent.parent

# Un evento REAL de Claude Code (Stop), copiado de una captura: así llega por stdin.
STOP_REAL = {
    "session_id": "96dc4849-0e8b-4dc4-b3cc-bc1231c3197a",
    "transcript_path": "/home/ana/.claude/projects/-x/96dc4849.jsonl",
    "cwd": "/home/ana/proyectos/tienda",
    "prompt_id": "1f25a27d", "permission_mode": "default", "effort": {"level": "medium"},
    "hook_event_name": "Stop", "stop_hook_active": False,
    "last_assistant_message": "Listo, la clave es sk-SECRETA", "background_tasks": [],
    "session_crons": [],
}


class ConProyecto(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        # resolve(): en macOS /var es un enlace a /private/var.
        self.dir = Path(self._tmp.name).resolve()
        estado.iniciar(self.dir)

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args):
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = main(list(args), cwd=self.dir)
        return codigo, salida.getvalue()


class TestIniciar(ConProyecto):
    def test_crea_la_carpeta_de_estado(self):
        self.assertTrue((self.dir / ".centro" / "tareas.json").exists())
        self.assertTrue((self.dir / ".centro" / "bitacora.md").exists())

    def test_iniciar_dos_veces_no_borra_nada(self):
        estado.agregar_tarea(self.dir, "algo")
        estado.iniciar(self.dir)
        self.assertEqual(len(estado.tareas(self.dir)), 1)

    def test_encuentra_el_proyecto_desde_una_subcarpeta(self):
        sub = self.dir / "src" / "app"
        sub.mkdir(parents=True)
        self.assertEqual(estado.raiz(sub), self.dir)

    def test_sin_iniciar_lo_dice(self):
        with tempfile.TemporaryDirectory() as otro:
            self.assertIsNone(estado.raiz(Path(otro)))


class TestTareas(ConProyecto):
    def test_agregar_listar_y_cerrar(self):
        t = estado.agregar_tarea(self.dir, "Validar el correo", prioridad="alta")
        self.assertEqual(len(t["id"]), 4)
        self.assertEqual([x["titulo"] for x in estado.tareas(self.dir)], ["Validar el correo"])
        estado.cerrar_tarea(self.dir, t["id"])
        self.assertEqual(estado.tareas(self.dir), [])
        self.assertEqual(len(estado.tareas(self.dir, todas=True)), 1)

    def test_las_abiertas_salen_por_prioridad(self):
        estado.agregar_tarea(self.dir, "baja", prioridad="baja")
        estado.agregar_tarea(self.dir, "alta", prioridad="alta")
        estado.agregar_tarea(self.dir, "media")
        self.assertEqual([t["titulo"] for t in estado.tareas(self.dir)], ["alta", "media", "baja"])

    def test_prioridad_invalida_falla(self):
        with self.assertRaises(ValueError):
            estado.agregar_tarea(self.dir, "x", prioridad="urgentisima")

    def test_cerrar_un_id_que_no_existe_falla(self):
        with self.assertRaises(KeyError):
            estado.cerrar_tarea(self.dir, "zzzz")


class TestBitacora(ConProyecto):
    def test_anotar_y_leer_las_ultimas(self):
        estado.anotar(self.dir, "Usamos SQLite: es un solo archivo", tipo="decision")
        estado.anotar(self.dir, "El test fallaba por la zona horaria", tipo="error")
        ultimas = estado.ultimas_notas(self.dir, 5)
        self.assertEqual(len(ultimas), 2)
        self.assertIn("decision", ultimas[0])
        self.assertIn("zona horaria", ultimas[1])

    def test_tipo_invalido_falla(self):
        with self.assertRaises(ValueError):
            estado.anotar(self.dir, "x", tipo="chisme")


class TestBrief(ConProyecto):
    def test_dice_tareas_notas_y_el_elenco(self):
        estado.agregar_tarea(self.dir, "Escribir el README", prioridad="alta")
        estado.anotar(self.dir, "Elegimos Flask", tipo="decision")
        texto = armar_brief(self.dir)
        self.assertIn("Escribir el README", texto)
        self.assertIn("Elegimos Flask", texto)
        self.assertIn("Hormiga", texto)
        self.assertIn("Mapache", texto)
        self.assertIn("Colibrí", texto)

    def test_sin_tareas_lo_dice_en_vez_de_callar(self):
        self.assertIn("no hay tareas abiertas", armar_brief(self.dir))

    def test_un_repo_recien_creado_sin_commits_es_un_repo(self):
        # Encontrado en la prueba de punta a punta: `git init` sin commits decía «no es un repositorio».
        import subprocess

        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.dir, check=True)
        texto = armar_brief(self.dir)
        self.assertIn("rama main", texto)
        self.assertNotIn("no es un repositorio", texto)

    def test_fuera_de_un_proyecto_no_revienta(self):
        with tempfile.TemporaryDirectory() as otro:
            self.assertIn("cm iniciar", armar_brief(Path(otro)))


class TestElenco(unittest.TestCase):
    """El material de clase usa su propio elenco, no los nombres del canon (decisión 2026-12-03)."""

    def test_el_plugin_trae_las_skills_y_subagentes_del_elenco(self):
        for skill in ("hormiga-construye", "mapache-revisa", "colibri-recibe"):
            self.assertTrue((RAIZ / "skills" / skill / "SKILL.md").is_file(), skill)
        for agente in ("mapache", "colibri"):
            self.assertTrue((RAIZ / "agents" / f"{agente}.md").is_file(), agente)

    def test_ningun_archivo_exportable_nombra_al_elenco_del_canon(self):
        import subprocess

        # Armados por partes para que este archivo, que también se publica, no los nombre.
        nombres = ("bea" + "ver", "ha" + "re", "wo" + "lf")
        canon = re.compile(r"\b(" + "|".join(nombres) + r")\b", re.IGNORECASE)
        archivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split()
        archivos += [str(p.relative_to(RAIZ)) for p in (RAIZ / "skills").rglob("*.md")]
        archivos += [str(p.relative_to(RAIZ)) for p in (RAIZ / "agents").glob("*.md")]
        con_canon = sorted({
            a for a in archivos
            if not a.startswith(("privado/", "herramientas/")) and not a.endswith(".png")
            and (RAIZ / a).is_file()
            and (canon.search(a) or canon.search((RAIZ / a).read_text(encoding="utf-8", errors="replace")))
        })
        self.assertEqual(con_canon, [])


class TestDocsInstalacion(unittest.TestCase):
    """El primer comando del taller no puede fallar (2026-12-03): en Linux y con el Python
    de Homebrew, `pip install` fuera de un entorno virtual se rechaza (PEP 668,
    «externally-managed-environment»). Medido en Linux Mint con Python 3.12."""

    DOCS = ("README.md", "taller/README.md")

    def test_todo_pip_install_va_dentro_de_un_entorno_virtual(self):
        for doc in self.DOCS:
            texto = (RAIZ / doc).read_text(encoding="utf-8")
            if "pip install" not in texto:
                continue
            venv = texto.find("python3 -m venv .venv")
            self.assertGreaterEqual(venv, 0, f"{doc}: falta crear el entorno virtual")
            self.assertLess(venv, texto.find("pip install"), f"{doc}: pip install antes del entorno virtual")
            self.assertNotIn("python3 -m pip install", texto, f"{doc}: pip del sistema, no del entorno")

    def test_explica_como_activarlo_en_windows_y_en_otra_terminal(self):
        for doc in self.DOCS:
            texto = (RAIZ / doc).read_text(encoding="utf-8")
            if "pip install" not in texto:
                continue
            self.assertIn("source .venv/Scripts/activate", texto, doc)
            self.assertIn("source .venv/bin/activate", texto, doc)

    def test_windows_tiene_su_propio_bloque(self):
        """En Windows, `python3` suele ser el atajo de la Microsoft Store, y Claude Code corre
        los hooks del plugin con Git Bash. El bloque de Windows lo ejecuta la CI tal cual."""
        for doc in self.DOCS:
            texto = (RAIZ / doc).read_text(encoding="utf-8")
            self.assertIn("py -m venv .venv", texto, doc)
            self.assertIn("Git for Windows", texto, doc)
            self.assertIn("Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser", texto, doc)
            # Dentro del entorno virtual, `python` existe en todos los sistemas; `python3`, no.
            self.assertNotIn("python3 -m unittest", texto, doc)


class TestTallerSkillPropia(unittest.TestCase):
    """Nivel 5 (2026-12-03): una skill escrita en `skills/<nombre>/` del proyecto del
    estudiante NO se carga en Claude Code; la de `.claude/skills/<nombre>/` sí. Medido con
    `claude -p --plugin-dir` sobre una tienda real: listó demo-cliente-b, no demo-cliente."""

    def nivel_5(self):
        texto = (RAIZ / "taller" / "README.md").read_text(encoding="utf-8")
        return texto.split("## Nivel 5", 1)[1].split("\n## ", 1)[0]

    def test_la_skill_del_estudiante_va_donde_el_agente_la_busca(self):
        nivel = self.nivel_5()
        self.assertIn(".claude/skills/<nombre>/SKILL.md", nivel)
        self.assertNotIn("Escribe una skill nueva en `skills/", nivel)

    def test_dice_como_comprobar_que_el_agente_la_ve(self):
        self.assertIn("qué skills tiene", self.nivel_5())


def _bloques_png(ruta):
    datos = ruta.read_bytes()
    assert datos[:8] == b"\x89PNG\r\n\x1a\n", f"{ruta} no es PNG"
    i, bloques = 8, []
    while i < len(datos):
        largo, tipo = struct.unpack(">I4s", datos[i:i + 8])
        bloques.append(tipo.decode("latin-1"))
        i += 12 + largo
    return datos, bloques


class TestIcono(unittest.TestCase):
    """El ícono del plugin lo eligió el director el 2026-12-03 (el trío). El portal de
    plugins fija el ícono del listado la primera vez: tiene que estar bien de entrada."""

    RUTA = RAIZ / ".claude-plugin" / "icon.png"

    def test_es_un_png_cuadrado_dentro_de_los_limites(self):
        datos, _ = _bloques_png(self.RUTA)
        ancho, alto = struct.unpack(">II", datos[16:24])
        self.assertEqual(ancho, alto, "el ícono tiene que ser cuadrado")
        self.assertTrue(512 <= ancho <= 2048, f"{ancho} px fuera de 512-2048")
        self.assertLess(len(datos), 2 * 1024 * 1024, "el ícono pesa 2 MB o más")


class TestImagenesSinMetadatos(unittest.TestCase):
    """Una imagen generada trae el id del trabajo y un manifiesto C2PA, que delatan la
    cuenta que la generó. El exportador no lee binarios, así que lo vigila esta prueba."""

    DE_IMAGEN = {"IHDR", "PLTE", "tRNS", "IDAT", "IEND", "gAMA", "sRGB", "cHRM", "pHYs", "sBIT", "bKGD"}

    def test_los_png_solo_llevan_bloques_de_imagen(self):
        pngs = [r for r in RAIZ.rglob("*.png") if not {".git", ".venv", "node_modules"} & set(r.parts)]
        self.assertTrue(pngs, "no encontré ningún PNG: la prueba no estaría midiendo nada")
        for ruta in pngs:
            _, bloques = _bloques_png(ruta)
            extra = sorted(set(bloques) - self.DE_IMAGEN)
            self.assertFalse(extra, f"{ruta.relative_to(RAIZ)} lleva metadatos: {extra}")


class TestCli(ConProyecto):
    def test_tarea_y_brief_por_la_linea_de_comandos(self):
        codigo, _ = self.cli("tarea", "agregar", "Probar el login", "--prioridad", "alta")
        self.assertEqual(codigo, 0)
        codigo, salida = self.cli("brief")
        self.assertEqual(codigo, 0)
        self.assertIn("Probar el login", salida)

    def test_anotar_por_la_linea_de_comandos(self):
        codigo, _ = self.cli("anotar", "Aprendí a usar git bisect", "--tipo", "aprendizaje")
        self.assertEqual(codigo, 0)
        self.assertIn("git bisect", estado.ultimas_notas(self.dir, 1)[0])

    def test_comando_desconocido_no_es_exito(self):
        codigo, _ = self.cli("volar")
        self.assertNotEqual(codigo, 0)


class TestAviso(unittest.TestCase):
    """Lo que sale de tu computador hacia el panel: estado, nunca contenido."""

    def test_no_sale_el_contenido_ni_las_rutas(self):
        r = resumir(STOP_REAL)
        texto = json.dumps(r)
        self.assertNotIn("sk-SECRETA", texto)
        self.assertNotIn("/home/ana", texto)
        self.assertNotIn("transcript", texto)

    def test_lleva_lo_minimo(self):
        r = resumir(STOP_REAL)
        self.assertEqual(r, {"evento": "Stop", "sesion": "96dc4849", "proyecto": "tienda", "fondo": 0})

    def test_evento_que_no_interesa_no_se_envia(self):
        self.assertIsNone(resumir({"hook_event_name": "PreCompact", "session_id": "x" * 8}))


class TestRegistroVentanas(unittest.TestCase):
    def test_estado_por_evento(self):
        reg = RegistroVentanas(reloj=lambda: 100.0)
        base = {"sesion": "abcd1234", "proyecto": "tienda"}
        self.assertEqual(reg.registrar(dict(base, evento="UserPromptSubmit"))["estado"], "trabajando")
        self.assertEqual(reg.registrar(dict(base, evento="Stop"))["estado"], "te_espera")
        self.assertEqual(reg.registrar(dict(base, evento="Stop", fondo=2))["estado"], "fondo")
        self.assertEqual(reg.registrar(dict(base, evento="SessionEnd"))["estado"], "cerrada")

    def test_te_espera_primero(self):
        reg = RegistroVentanas(reloj=lambda: 100.0)
        reg.registrar({"evento": "UserPromptSubmit", "sesion": "a", "proyecto": "p"})
        reg.registrar({"evento": "Stop", "sesion": "b", "proyecto": "p"})
        self.assertEqual([v["sesion"] for v in reg.listar()], ["b", "a"])

    def test_evento_invalido(self):
        reg = RegistroVentanas()
        with self.assertRaises(ValueError):
            reg.registrar({"evento": "Borrar", "sesion": "a"})


class TestPanel(ConProyecto):
    def setUp(self):
        super().setUp()
        self.app = AppPanel(self.dir, token="T0KEN123")

    def test_sin_token_no_muestra_nada(self):
        estado_http, _, _ = self.app.get("/api/estado", token=None)
        self.assertEqual(estado_http, 401)

    def test_con_token_muestra_tareas_y_ventanas(self):
        estado.agregar_tarea(self.dir, "Subir la tienda")
        estado_http, _, cuerpo = self.app.get("/api/estado", token="T0KEN123")
        self.assertEqual(estado_http, 200)
        datos = json.loads(cuerpo)
        self.assertEqual(datos["tareas"][0]["titulo"], "Subir la tienda")
        self.assertEqual(datos["ventanas"], [])

    def test_los_avisos_solo_se_aceptan_desde_este_computador(self):
        cuerpo = json.dumps(resumir(STOP_REAL)).encode()
        estado_http, _, _ = self.app.post("/api/evento", cuerpo, ip="192.168.1.50")
        self.assertEqual(estado_http, 403)
        estado_http, _, _ = self.app.post("/api/evento", cuerpo, ip="127.0.0.1")
        self.assertEqual(estado_http, 200)
        _, _, datos = self.app.get("/api/estado", token="T0KEN123")
        self.assertEqual(json.loads(datos)["ventanas"][0]["estado"], "te_espera")

    def test_la_pagina_pide_el_token(self):
        estado_http, tipo, _ = self.app.get("/", token=None)
        self.assertEqual(estado_http, 401)
        estado_http, tipo, html = self.app.get("/", token="T0KEN123")
        self.assertEqual(estado_http, 200)
        self.assertIn("text/html", tipo)


class TestPuertoOcupado(ConProyecto):
    """Encontrado en la prueba real: otro programa escuchaba en 127.0.0.1 en el mismo puerto
    y el panel arrancó igual en 0.0.0.0. Los avisos locales iban a parar al OTRO programa."""

    def test_si_otro_programa_escucha_el_panel_no_arranca(self):
        import socket

        ocupante = socket.socket()
        ocupante.bind(("127.0.0.1", 0))
        ocupante.listen(1)
        puerto = ocupante.getsockname()[1]
        try:
            codigo, _ = self.cli("panel", "--puerto", str(puerto))
            self.assertEqual(codigo, 1)
        finally:
            ocupante.close()


class TestPanelCorreEnCelularesViejos(unittest.TestCase):
    """El panel tiene que abrir en un Android de 2013 (WebView Chromium 65): nada de
    sintaxis que llegó después. Probado de verdad en una Galaxy Tab 3."""

    def test_sin_javascript_moderno(self):
        html = (RAIZ / "centro" / "panel.html").read_text(encoding="utf-8")
        script = html.split("<script>", 1)[1]
        prohibido = {
            "función flecha": r"=>",
            "const": r"\bconst\s",
            "let": r"\blet\s",
            "plantilla con backticks": r"`",
            "optional chaining": r"\?\.",
            "nullish": r"\?\?",
            "fetch": r"\bfetch\(",
            "async/await": r"\basync\s|\bawait\s",
        }
        for nombre, patron in prohibido.items():
            self.assertIsNone(re.search(patron, script), f"panel.html usa {nombre}")

    def test_sin_gap_en_flex(self):
        html = (RAIZ / "centro" / "panel.html").read_text(encoding="utf-8")
        self.assertNotRegex(html.split("<script>", 1)[0], r"\bgap\s*:")


if __name__ == "__main__":
    unittest.main()
