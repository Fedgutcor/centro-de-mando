---
name: arranque
description: Empezar una sesión de trabajo con el estado real del proyecto. Úsala al iniciar, al retomar un proyecto o cuando no esté claro qué hacer ahora. Lee el brief, elige UNA tarea y define qué significa "terminado" antes de tocar código.
---

# Arranque: saber dónde estás antes de moverte

Un agente empieza cada sesión sin memoria. Si no lee el estado, lo inventa.

## Pasos

1. Corre `cm brief`. Lee la rama, los cambios sin commit, las tareas y la bitácora.
2. Si hay cambios sin commit que no son tuyos, **pregunta** antes de tocarlos.
3. Elige **una** tarea (la de mayor prioridad, salvo que la persona diga otra).
   Si no hay ninguna, propón una y créala: `cm tarea agregar "..." --prioridad alta`.
4. Escribe en una o dos frases el **criterio de terminado**, pensando en el Colibrí (quien
   recibe el trabajo): "El Colibrí puede ___ y ve ___".
5. Confirma ese criterio con la persona antes de construir.

## Cómo sabes que el arranque salió bien

- Puedes decir en una línea qué tarea vas a hacer y cómo se comprueba que quedó.
- No supusiste nada que el brief ya decía.

## Error típico

Empezar a programar por lo que "parece" que falta. Diez minutos después hay tres
cosas a medias y ninguna terminada.
