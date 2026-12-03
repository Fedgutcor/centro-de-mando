# Centro de mando

**Un harness básico para trabajar con agentes de IA de programación.** En español,
sin dependencias, hecho para aprender en un taller.

Un agente de IA (Claude Code, Codex, Gemini CLI, OpenCode…) es muy capaz, pero
empieza cada sesión sin memoria, tiende a dar las cosas por terminadas sin
probarlas y no te avisa cuando te necesita. Un *harness* es todo lo que rodea al
modelo para que trabaje bien: reglas, memoria, pasos de trabajo y avisos. Este es
uno pequeño, para entender cada pieza antes de usar uno grande.

<p align="center"><img src="docs/panel-en-tablet-2013.png" width="720" alt="El panel del centro de mando en una tablet Samsung de 2013: una ventana del agente espera, otra está trabajando, y debajo las tareas abiertas y la bitácora."><br>
<sub>El panel funcionando en una Galaxy Tab 3 de 2013 (Android 7, navegador de 2018). Datos de demostración.</sub></p>

## Qué trae

| Pieza | Para qué sirve | Dónde |
|---|---|---|
| **Reglas** | Cómo debe trabajar cualquier agente en tu proyecto | `AGENTS.md` (y `CLAUDE.md`, que lo importa) |
| **Brief** | Lo que el agente necesita saber al arrancar: rama, cambios, tareas, decisiones | `cm brief` |
| **Tareas** | Una lista corta con prioridad, en un archivo que se ve en git | `cm tarea` |
| **Bitácora** | La memoria entre sesiones: decisiones, errores y aprendizajes | `cm anotar` |
| **El elenco** | Tres formas de mirar cada tarea: construir, revisar, recibir | `skills/` y `agents/` |
| **Panel** | Tu celular o tablet vieja te muestra qué ventana del agente te espera | `cm panel` |
| **Hooks** | Conectan todo solo: brief al arrancar y aviso al terminar cada turno | `hooks/hooks.json` |

Todo es Python de la biblioteca estándar (3.9 o más) y archivos de texto. No hay
cuentas, servidores externos ni telemetría.

## El elenco

Cada tarea pasa por tres momentos, y cada uno lo encarna un personaje:

- **Hormiga construye.** Es la que lo hace por primera vez y se equivoca como
  cualquiera. Por eso carga una pieza a la vez: primero la prueba que falla, después
  el código que la pasa.
- **Mapache revisa.** Ya se tragó algo malo una vez y sabe por qué: desde entonces
  lava todo antes de comérselo. No acepta "debería funcionar": pide ver la salida real.
- **Colibrí recibe.** Es quien recibe tu trabajo: un cliente, un compañero, tu profe.
  Llega, prueba y, si no encuentra lo que buscaba, se va. No lee tu código: lo usa.
  Si no puede usarlo, no está terminado.

## Instalar

### Con Claude Code (como plugin)

```bash
claude plugin marketplace add Fedgutcor/centro-de-mando
claude plugin install centro-de-mando@centro-de-mando
```

Eso instala las skills, los subagentes `mapache` y `colibri`, y los hooks. El comando `cm`
queda disponible dentro de las sesiones de Claude Code.

### Con cualquier otro agente (o sin agente)

```bash
git clone https://github.com/Fedgutcor/centro-de-mando
cd centro-de-mando
python3 -m venv .venv            # Windows, en Git Bash: py -m venv .venv
source .venv/bin/activate        # Windows, en Git Bash: source .venv/Scripts/activate
pip install -e .                 # deja el comando `cm` instalado en el entorno
```

Cada terminal nueva necesita el entorno activado. Linux y el Python de Homebrew no dejan
instalar paquetes en el Python del sistema (`externally-managed-environment`): por eso va
en `.venv`.

**En Windows** usa Git Bash, que viene con [Git for Windows](https://git-scm.com/downloads/win):
Claude Code corre con él los hooks del plugin, y sin él los corre con PowerShell, para el
que no están escritos. Usa `py` y no `python3`: en Windows, `python3` suele ser un atajo de
la Microsoft Store que no ejecuta nada. En PowerShell, el entorno se activa con
`.venv\Scripts\Activate.ps1`; si dice que la ejecución de scripts está deshabilitada, la
documentación de Python indica `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

Copia `AGENTS.md` a la raíz de tu proyecto. Ahí se le pide al agente correr `cm brief`
al empezar.

- **Codex, OpenCode y Copilot** leen `AGENTS.md` solos.
- **Gemini CLI** lee `GEMINI.md` por defecto. Para que lea `AGENTS.md`, crea
  `.gemini/settings.json` con `{"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}}`
  ([documentación](https://geminicli.com/docs/cli/gemini-md/)).
- Los avisos al panel necesitan que tu agente tenga hooks; los de este repo están
  escritos para Claude Code.

Este kit se probó de punta a punta con Claude Code. Con los demás agentes, lo de arriba
sale de su documentación: si encuentras una diferencia, abre un issue.

## Los primeros cinco minutos

```bash
cd mi-proyecto
cm iniciar                                    # crea .centro/ con tareas y bitácora
cm tarea agregar "Validar el correo" --prioridad alta
cm anotar "Usamos SQLite: es un solo archivo" --tipo decision
cm brief                                      # lo que verá el agente al arrancar
cm verificar                                  # ✓ ✗ ? de cada pieza
```

Abre tu agente en esa carpeta y pregúntale qué tarea hay abierta. Si responde sin
buscarla, el brief le llegó.

## El panel en tu celular viejo

```bash
cm panel
```

Imprime una dirección como `http://192.168.1.23:8642/?t=3fa9c1d2`. Ábrela en el
navegador de un celular o tablet conectado a la **misma red Wi-Fi**. Cada vez que
una ventana del agente termina su turno, el panel la muestra arriba, resaltada:
**te toca a ti**. Con "Sonido al terminar" también suena.

Funciona en navegadores de hace diez años porque su JavaScript está escrito como en
2013 (`var`, `function`, `XMLHttpRequest`). Un test del repositorio lo vigila.

## Cómo funciona por dentro

```
Claude Code dispara un hook (arranque, tu mensaje, fin de turno, cierre)
  ├─ SessionStart → cm brief   → lo que imprime entra al contexto del agente
  └─ todos         → cm aviso   → lee el evento (JSON por stdin) y lo resume
                                   → POST a 127.0.0.1:8642/api/evento
                                        → cm panel guarda el estado en memoria
                                             → el celular pide /api/estado cada 10 s
```

- **Qué sale de tu computador hacia el panel:** el tipo de evento, 8 letras de la
  sesión y el nombre de la carpeta. Nunca tu mensaje, la respuesta ni rutas.
- **Falla abierto:** si el panel está apagado, el aviso se pierde en silencio y el
  agente sigue normal.
- **Cómo se apaga:** desinstala el plugin, o borra la sección `hooks` que copiaste.

## Seguridad, en corto

- Los avisos sólo se aceptan desde tu propio computador. Nadie en la red puede
  inventarte ventanas.
- Para ver el panel hace falta el token que imprime `cm panel`.
- Es HTTP sin cifrar: úsalo en tu casa o en el salón, no en una red pública.
- El panel sólo muestra. No aprueba permisos ni ejecuta nada.

## Taller

[`taller/`](taller/README.md) tiene una sesión de tres horas en cinco niveles, de
"mi agente no recuerda nada" a "mi celular viejo me avisa cuándo me toca".

## Cuando quieras más

Este kit es chico a propósito: cada pieza se puede leer en una tarde. Cuando lo
entiendas, mira colecciones más grandes como
[anthropics/skills](https://github.com/anthropics/skills) u
[obra/superpowers](https://github.com/obra/superpowers).

## Créditos

La idea del panel en un teléfono viejo viene de
[PhoneBox](https://github.com/ersinkoc/phonebox) (licencia MIT), un proyecto mucho
más completo para Windows, Linux y macOS. Este repositorio no reutiliza su código:
reconstruye la idea en mínimo para enseñar cómo funciona.

## Licencia

[MIT](LICENSE)
