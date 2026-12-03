# Taller · Tu propio centro de mando para agentes de IA

**Duración:** 3 horas · **Nivel:** sabes usar la terminal y git básico · **Trae:** tu
computador con un agente de IA instalado (Claude Code, Codex, Gemini CLI u OpenCode) y,
si tienes, un celular o tablet vieja.

Al final tendrás un proyecto donde el agente arranca sabiendo qué hay que hacer,
trabaja con pruebas, deja memoria escrita y te avisa en otra pantalla cuando te toca.

## Antes de empezar (10 min)

En macOS y Linux:

```bash
git clone https://github.com/Fedgutcor/centro-de-mando
cd centro-de-mando
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -t .      # deben pasar todas
cm --version
```

En Windows, en **Git Bash** (viene con [Git for Windows](https://git-scm.com/downloads/win)):

```bash
git clone https://github.com/Fedgutcor/centro-de-mando
cd centro-de-mando
py -m venv .venv                               # si `py` no existe: python -m venv .venv
source .venv/Scripts/activate
pip install -e .
python -m unittest discover -s tests -t .      # deben pasar todas
cm --version
```

Si alguna prueba falla, avisa antes de seguir: es más fácil arreglarlo ahora.

**Por qué el entorno virtual:** Linux y el Python de Homebrew no dejan instalar paquetes
en el Python del sistema (el error dice `externally-managed-environment`). El entorno
`.venv` es una carpeta solo para este proyecto. Cada terminal nueva lo necesita activado
otra vez: `source .venv/bin/activate` (en Windows, `source .venv/Scripts/activate`). Si
`cm` "no existe", casi siempre es eso.

**Por qué Git Bash en Windows:** Claude Code corre los hooks del plugin con Git Bash; si
no lo encuentra, los corre con PowerShell, y los de este plugin están escritos para Git
Bash. Y `py` en vez de `python3`, porque en Windows `python3` suele ser un atajo de la
Microsoft Store que no ejecuta nada. Si prefieres PowerShell para lo demás, el entorno se
activa con `.venv\Scripts\Activate.ps1`; si responde que la ejecución de scripts está
deshabilitada, la documentación de Python indica correr una vez
`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

---

## Nivel 1 · El agente sin memoria (25 min)

**Idea:** un agente empieza cada sesión de cero. Si no le das el estado, lo adivina.

1. Crea un proyecto de práctica al lado del repositorio, no adentro:
   `cd .. && mkdir tienda && cd tienda && git init`.
2. Abre tu agente ahí y pídele: "¿Qué estábamos haciendo en este proyecto?". Anota
   qué responde.
3. Ahora: `cm iniciar`, agrega dos tareas con `cm tarea agregar` y una decisión con
   `cm anotar ... --tipo decision`.
4. Copia `AGENTS.md` del repositorio a `tienda/`: `cp ../centro-de-mando/AGENTS.md .`
5. Abre una sesión nueva y repite la pregunta.

**Cómo sabes que funcionó (Colibrí):** la segunda respuesta nombra tus tareas reales.

**Para pensar:** ¿qué inventó el agente la primera vez? Eso es lo que hace cuando le
falta contexto.

---

## Nivel 2 · Reglas que se cumplen (30 min)

**Idea:** las reglas buenas son pocas, concretas y explican por qué existen.

1. Lee `AGENTS.md` en voz alta con tu compañero. Para cada regla, respondan: ¿qué error
   evita?
2. Agrega **una** regla propia de tu proyecto (por ejemplo: "los precios siempre en
   pesos, sin decimales").
3. Pídele al agente algo que choque con esa regla y mira si la respeta.

**Cómo sabes que funcionó:** el agente cita tu regla o actúa según ella sin que se la
recuerdes.

**Reto:** escribe una regla que el agente NO cumpla. ¿Qué tiene de distinto? (Suele ser
vaga: "escribe buen código" no se puede comprobar.)

---

## Nivel 3 · El elenco: construir, revisar, recibir (50 min)

**Idea:** el agente que escribe el código no es el mejor juez de su propio código.

Tarea: una función que valide correos para el formulario de la tienda.

1. **Colibrí primero (10 min).** Escribe con tu agente el criterio de terminado:
   "El Colibrí escribe su correo con mayúsculas y espacios al final, y el formulario lo
   acepta; escribe `ana@` y le explica qué falta". Usa la skill `colibri-recibe`.
2. **Hormiga construye (20 min).** Pide al agente que use `hormiga-construye`: la prueba
   primero. **Exige ver la prueba en rojo** antes del código.
3. **Mapache revisa (10 min).** Delega en el subagente `mapache` (en Claude Code) o pide una
   revisión con la skill `mapache-revisa`. Tiene que mostrar la salida de las pruebas y
   probar dos casos nuevos.
4. **Colibrí acepta (10 min).** Subagente `colibri` o skill `colibri-recibe`: tabla de
   criterios con ✓ o ✗.

**Cómo sabes que funcionó:** tienes las tres salidas (rojo, verde y la tabla del Colibrí)
y al menos un caso que el Mapache encontró y la Hormiga no.

**Para pensar:** ¿en qué momento el agente quiso decir "listo" sin mostrar nada?

---

## Nivel 4 · Tu celular viejo como panel (40 min)

**Idea:** los *hooks* son el sistema nervioso del harness: el agente avisa solo,
sin que nadie se lo pida en cada mensaje.

1. En Claude Code, instala el plugin (ver el README). Con otro agente, lee
   `hooks/hooks.json` y busca cómo se configuran hooks en el tuyo.
2. En una terminal aparte, activa el entorno y corre `cm panel`. Abre la dirección que
   imprime en tu celular (misma Wi-Fi).
3. Abre dos sesiones del agente en `tienda/` y dale una tarea larga a cada una.
4. Mira el panel: cuando una termine su turno, sube a la cabeza y se resalta.
5. Lee `centro/aviso.py` y responde: ¿qué datos salen de tu computador y cuáles no?

**Cómo sabes que funcionó:** el panel cambió solo a "te toca a ti" sin que tocaras
nada.

**Si no carga en el celular:** muchas redes de universidad aíslan los dispositivos
entre sí. Crea un punto de acceso con el celular y conecta el computador a él. Si el
computador pregunta si Python puede recibir conexiones, di que sí.

---

## Nivel 5 · Tu propia skill y el cierre (35 min)

1. Escribe una skill nueva en `tienda/.claude/skills/<nombre>/SKILL.md` para algo que
   repites en tu proyecto (por ejemplo, "preparar la demo para el cliente"). Copia la
   forma de `../centro-de-mando/skills/cierre/SKILL.md`: qué es, pasos, cómo sabes que
   terminó.

   **Ojo con la carpeta.** Claude Code busca las skills de tu proyecto en
   `.claude/skills/`. La carpeta `skills/` del centro de mando funciona porque ese
   repositorio es un plugin; en tu proyecto, el agente no la ve. Con otro agente,
   busca en su documentación dónde lee las skills.
2. Abre una sesión nueva y pregúntale al agente qué skills tiene: la tuya tiene que
   aparecer con su nombre. Después pídele algo que la active.
3. Cierra con la skill `cierre`: bitácora al día, tarea cerrada, nada sin commit y la
   retro de tres preguntas.

**Cómo sabes que funcionó:** abre una sesión nueva y pide "retoma donde quedamos". El
agente arranca desde tu bitácora, no desde cero.

---

## Lo que te llevas

- Un `AGENTS.md` que puedes copiar a cualquier proyecto.
- Un hábito: prueba primero, evidencia antes de "listo", memoria escrita.
- Un panel que funciona en hardware que ibas a botar.

---

## Para seguir

Este taller enseña lo básico a propósito. El siguiente paso es
[Superpowers](https://github.com/obra/superpowers) (licencia MIT), una de las colecciones de
skills más usadas para trabajar con agentes. Vas a reconocer el método de hoy, más desarrollado:
pregunta qué quieres antes de construir (`brainstorming`), arma un plan en tareas
chicas, exige la prueba que falla primero (`test-driven-development`) y busca la causa
de un error antes de arreglarlo (`systematic-debugging`).

En Claude Code se instala con:

```
/plugin install superpowers@claude-plugins-official
```

Funciona también en Codex, Gemini CLI, OpenCode y otros agentes; cada uno tiene sus
instrucciones en el README del proyecto. Úsalo sobre un proyecto donde ya tengas el
hábito de la evidencia: ese hábito es lo que lo hace funcionar.
