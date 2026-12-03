---
name: mapache-revisa
description: Revisar un cambio con evidencia antes de darlo por bueno. Úsala antes de decir "listo", antes de un commit importante o un pull request, y cuando algo "debería funcionar" pero nadie lo comprobó. El Mapache es el que ya se equivocó y sabe dónde mirar.
---

# Mapache revisa: la salida real, no la promesa

El Mapache ya se tragó algo malo una vez y sabe por qué. Desde entonces lava todo
antes de comérselo: no se traga un "debería funcionar", pide ver la salida.

## Pasos

1. Lee el cambio completo: `git diff` (o `git diff main...HEAD`).
2. Corre las pruebas y **pega la salida** en tu respuesta, con el número de pruebas
   que pasaron.
3. Ejecuta el programa como se usa de verdad (no sólo las pruebas) y muestra qué pasó.
4. Busca el caso que nadie probó: entrada vacía, texto con tildes, un archivo que no
   existe, dos veces seguidas, sin internet.
5. Revisa que no se cuelen secretos: `git diff | grep -iE "key|token|secret|password"`.

## Tres trampas que el Mapache conoce

- **Éxito vacío.** Un comando que "terminó bien" pero no hizo nada (0 archivos, 0 pruebas
  ejecutadas) no es un éxito. Mira cuánto trabajo hizo, no sólo si falló.
- **No encontrar no es que no haya.** Una búsqueda vacía puede significar que buscaste
  mal. Dilo como "no lo encontré buscando X".
- **El síntoma no es la causa.** Que el error desaparezca no prueba que entendiste
  por qué ocurría. Explica la causa con una línea de evidencia.

## Resultado

Un veredicto claro: **aprobado**, **cambios pedidos** (con la lista) o **no se pudo
verificar** (y qué faltó). Nunca un "parece bien".
