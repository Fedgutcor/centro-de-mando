---
name: hormiga-construye
description: Construir una funcionalidad o arreglar un error con la prueba primero (rojo → verde → ordenar). Úsala al implementar cualquier lógica nueva o al corregir un bug. La Hormiga es la que lo hace por primera vez y por eso carga una pieza a la vez, en pasos que puede comprobar.
---

# Hormiga construye: la prueba primero, después el código

La Hormiga hace algo por primera vez y se equivoca como cualquiera. Su ventaja no
es saber más: carga una pieza a la vez, en pasos tan chicos que cada error se ve
al instante.

## El ciclo

1. **Rojo.** Escribe una prueba que describa lo que debe pasar, como lo usaría
   alguien de verdad. Córrela y **mírala fallar**. Si pasa sin código nuevo, la
   prueba no está probando lo que crees.
2. **Verde.** Escribe el código mínimo para que pase. Nada extra.
3. **Ordenar.** Con la prueba en verde, mejora nombres y estructura. Vuelve a
   correrla.
4. Repite con el siguiente comportamiento.

## Para un error (bug)

Antes de arreglarlo, escribe la prueba que lo **reproduce** y mírala fallar. Si no
puedes reproducirlo, todavía no entiendes el error.

## Reglas

- Un cambio por vez. Si tocaste cinco archivos sin correr nada, retrocede.
- Commit cuando la prueba pasa: `git add -p && git commit -m "..."`.
- Si te atascas tres veces en lo mismo, anótalo (`cm anotar "..." --tipo error`) y pide
  ayuda en vez de insistir.

## Cómo sabes que la Hormiga terminó

Muestras la salida de las pruebas: primero en rojo y después en verde.
