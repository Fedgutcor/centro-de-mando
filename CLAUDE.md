@AGENTS.md

## Sólo para Claude Code

- Este repositorio es también un plugin: trae las skills `arranque`, `hormiga-construye`,
  `mapache-revisa`, `colibri-recibe` y `cierre`, y los subagentes `mapache` y `colibri`.
- Para una revisión que no se contagie de tu propia mirada, delega en el subagente
  `mapache`. Para la prueba de aceptación, en `colibri`.
- Los hooks del plugin inyectan `cm brief` al arrancar la sesión y avisan al panel
  (`cm panel`) cuando terminas un turno.
