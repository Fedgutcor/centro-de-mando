"""Imprime el bloque «Antes de empezar» del taller para este sistema, listo para bash.

La CI lo ejecuta al pie de la letra: así el primer paso del taller se prueba en Linux, macOS
y Windows (en Git Bash) tal como lo copia un estudiante, no con los comandos que la CI
prefiere. Se omiten `git clone` y `cd`: la CI ya está dentro del repositorio.

Uso: python .github/bloque_antes_de_empezar.py <Linux|macOS|Windows>
"""

import re
import sys
from pathlib import Path

TALLER = Path(__file__).resolve().parent.parent / "taller" / "README.md"

texto = TALLER.read_text(encoding="utf-8")
seccion = texto.split("## Antes de empezar", 1)[1].split("\n## ", 1)[0]
bloques = re.findall(r"```bash\n(.*?)```", seccion, flags=re.S)
es_windows = sys.argv[1] == "Windows"
elegidos = [b for b in bloques if ("py -m venv" in b) == es_windows]
if len(elegidos) != 1:
    sys.exit(f"esperaba un bloque para {sys.argv[1]} y encontré {len(elegidos)}")
lineas = [l for l in elegidos[0].splitlines() if not l.startswith(("git clone ", "cd centro-de-mando"))]
print("set -ex")
print("\n".join(lineas))
