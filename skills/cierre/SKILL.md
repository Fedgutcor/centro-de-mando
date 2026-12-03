---
name: cierre
description: Cerrar una sesión de trabajo sin perder lo aprendido. Úsala al terminar una tarea o antes de irte. Deja la bitácora al día, las tareas en su estado real, nada sin commit y una retro honesta de tres preguntas.
---

# Cierre: que la próxima sesión no empiece de cero

Lo que no se escribe, se pierde: el agente de mañana no recuerda la conversación de hoy.

## Pasos

1. Corre las pruebas una última vez y muestra el resultado.
2. Anota en la bitácora lo que alguien necesitaría saber mañana:
   - una decisión: `cm anotar "Usamos X porque Y" --tipo decision`
   - un error y su causa: `cm anotar "Fallaba por Z" --tipo error`
   - algo aprendido: `cm anotar "..." --tipo aprendizaje`
3. Cierra la tarea si cumplió el criterio del Colibrí (`cm tarea hecha <id>`). Si no, déjala
   abierta y anota qué falta.
4. `git status`: nada sin commit. Si quedó a medias, commit con el prefijo `wip:`.

## Retro de tres preguntas

Responde en una línea cada una (si no hay nada, se dice "nada" y punto):

1. ¿Qué haría distinto?
2. ¿Qué error cometí?
3. ¿Qué señal ignoré?
