# Compatibilidad del piloto

[English](compatibility.md) | Español

Comprobación de Fase 0, 2026-11-28. «Documentado» indica lo que describe la fuente oficial; «observado» se limita al entorno y al comando indicados. La documentación consultada es la edición pública vigente: Context7 no disponía de una edición indexada para las dos versiones exactas.

## Instalación observada

| Comprobación | Resultado local |
|---|---|
| `uname -sm`, `command -v opencode openchamber` | Linux x86_64; CLI en `~/.opencode/bin/opencode` y `~/.bun/bin/openchamber`. |
| `opencode --version`, `opencode api get /api/info` | CLI y servidor consultado: **2.4.2**. |
| `openchamber --version`, `openchamber status` | CLI **2.8.1** y un daemon local activo; el estado no informa de la versión del proceso del daemon. |
| `opencode debug paths`, `opencode debug config` | Configuración de usuario en `~/.config/opencode`; fuentes enumeradas: su `opencode.jsonc`, su directorio, `~/.config/openchamber/run/instances/<pid>/opencode.managed.json` y `~/.opencode`. Hay plugins y MCP existentes y una capa gestionada que registra el control de OpenChamber. No hay documento local del proyecto en esa lista. Se inspeccionaron rutas y estructura, sin conservar valores sensibles. |
| `opencode debug agents` | Siete IDs integrados en este checkout: `build`, `compaction`, `explore`, `general`, `plan`, `summary` y `title`. No había archivos de agente en los directorios globales inspeccionados. Volver a comprobar colisiones en el piloto antes de activar el perfil. |
| `opencode api get /openapi.json` | Operaciones V2 de lectura para agentes, skills, fuentes de configuración y entradas de instrucciones de sesión (estas últimas experimentales). |
| `opencode api get /api/skill` en el entorno actual | `data` contiene 11 entradas, incluidas `verification-planning` y `openchamber-extensions`. Esto prueba enumeración con la instalación actual, no descubrimiento del perfil local. |
| `tools.openchamber({action:"models.list"})` en Code Mode | `ok: true`, `schemaVersion: 1`. El catálogo de esta sesión anuncia `session.create`, `session.send`, `session.status` y `session.moveToWorktree`. Solo se ejecutó la consulta de modelos; también se verificó que `session.status` sin `sessionId` devuelve error de uso. No se comprobó creación, movimiento ni herencia. |

## Matriz de configuración

| Área | V1, referencia de migración | V2, objetivo 2.4.2 | Nivel de comprobación |
|---|---|---|---|
| Configuración | `opencode.json(c)`; claves históricas `agent`, `permission` y `tools`. | `opencode.json(c)` o `.opencode/opencode.json(c)`; `agents`, `permissions`, `instructions`. Fuentes combinadas. La guía describe fuentes globales, del proyecto y overrides; inspeccionar siempre la lista efectiva, incluidas capas gestionadas. | La sonda enumeró primero el JSON de raíz y luego el JSONC en `.opencode`. No verificó la elección efectiva de `default_agent` ante el conflicto. |
| Agentes | Markdown con campos V1; se documenta traducción en V2, con limitaciones. | `.opencode/agents/<id>.md`, cuerpo como instrucciones del rol; `mode: primary` o `subagent`, frontmatter nativo. | Descubrimiento local de un agente `primary` confirmado. Invocación de hijos pendiente. |
| Permisos | Objeto `permission` por herramienta; `bash`, `task`. | Array ordenado `permissions` con `action`, `resource`, `effect`; `shell`, `subagent`, `edit`, `read`, `skill`, `external_directory` y acciones de las herramientas expuestas. La última coincidencia gana; se agregan reglas del agente a las comunes. Cada hijo usa sus propias reglas. | El listado aislado mostró `shell: deny` común y `edit: deny` del agente. No se ejecutaron herramientas para ensayar denegación, precedencia de decisiones ni permisos del hijo. |
| Constitución e instrucciones | `AGENTS.md` e `instructions` documentados. | `AGENTS.md` se complementa mediante `instructions`; preferir `instructions: ["CONSTITUTION.md"]` de forma directa. Las entradas pueden acumularse entre fuentes; inspeccionar reglas globales y locales. | Se leyó `instructions` en la fuente declarada. No se observó su entrega efectiva al modelo ni a hijos o sesiones nuevas. |
| Skills | `SKILL.md` con `name` y `description`; mecanismo histórico compatible según guía. | `.opencode/skills/<id>/SKILL.md`; `skills` permite declarar directorios adicionales; acceso regulable con `skill`. | Enumeración gestionada confirmada para las skills existentes. `--standalone` devolvió `data: []` para una skill sintética, con y sin Git, ubicación explícita y directorio en `skills`. La consulta gestionada dirigida al fixture tampoco listó el marcador. Un servidor privado `serve` no produjo una consulta satisfactoria (`api --server` salió 1); ese intento no diagnostica el descubrimiento. |
| OpenChamber | No comprobado ni objetivo del piloto. | Integración opcional. Seleccionar el control nativo solo para sesiones visibles y worktrees cuando exista y se autorice; delegación interna por OpenCode. | Herramienta activa en esta sesión; acciones mutantes y visibilidad de hijos sin probar (Fase 5). |

V1 se conserva como referencia, sin compromiso de soporte. No mezclar permisos V1 y V2 en el mismo agente. Un listado de configuración, habilidades o agentes no sustituye una prueba de ejecución.

## Ensayo reproducible de descubrimiento

Usar un directorio temporal nuevo bajo `/tmp/opencode`, un `HOME` temporal y `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`, `XDG_STATE_HOME` temporales. Heredar solo el `PATH` necesario para la CLI, sin `OPENCODE_CONFIG` ni credenciales. En las sondas se usó `tempfile.TemporaryDirectory` de Python, con limpieza al cerrar; no se lanzó un modelo.

Desde ese directorio, preparar los siguientes archivos sintéticos:

- `opencode.json`: `{"default_agent":"build","instructions":["P0-RULES.md"]}`; `P0-RULES.md` con un marcador de texto.
- `.opencode/opencode.jsonc`: `{"default_agent":"dta-p0-probe","permissions":[{"action":"shell","resource":"*","effect":"deny"}]}`.
- `.opencode/agents/dta-p0-probe.md`: cuerpo con un marcador y frontmatter `description`, `mode: primary` y `permissions` con una regla `action: edit`, `resource: '*'`, `effect: deny`.
- `.opencode/skills/dta-p0-probe/SKILL.md`: cuerpo con un marcador y frontmatter `name: dta-p0-probe` y `description`.

| Comando ejecutado | Resultado |
|---|---|
| `opencode debug config --standalone` | Salida 0; devuelve los dos documentos y su contenido declarado, en el orden descrito. |
| `opencode debug agents --standalone` | Salida 0; encuentra `dta-p0-probe` en modo `primary` y muestra ambas reglas `deny`. |
| `opencode api --standalone get /api/config` | Salida 0; devuelve una lista de fuentes, no un objeto de configuración final. El primer verificador que esperaba un objeto falló. |
| `opencode api --standalone get /api/skill` | Salida 0; marcador ausente de `data`. La comprobación que exigía el marcador falló. `location[directory]` explícito se confirmó en la respuesta, pero no cambió el resultado. |

Para repetir una consulta por directorio contra una instancia concreta, comprobar primero su `/openapi.json`. En 2.4.2, `GET /api/skill` y `GET /api/agent` admiten `location[directory]` y devuelven `{ location, data }`. Filtrar la respuesta antes de registrar: el catálogo incluye contenido de skills y los agentes pueden incluir instrucciones.

## Actualización de Fase 1

2026-11-29: el servidor privado requiere autenticación incluso en loopback. Con credenciales efímeras y después de inicializar sesiones, `GET /api/skill` sí enumeró la skill sintética en `.opencode/skills/`. No se ha aislado la causa exacta del listado vacío en Fase 0 ni se ha ensayado la activación de skills como herramienta. Véase [piloto local](local-pilot.es.md).

## Fuentes oficiales

- OpenCode: [índice V2](https://opencode.ai/docs/), [configuración](https://opencode.ai/docs/config/), [agentes](https://opencode.ai/docs/agents/), [permisos](https://opencode.ai/docs/permissions/), [instrucciones](https://opencode.ai/docs/instructions/), [skills](https://opencode.ai/docs/skills/), [migración V1 → V2](https://opencode.ai/docs/migrate-v1/), [configuración V1](https://opencode.ai/v1/docs/config/).
- OpenChamber: [Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/), [Worktree Sessions](https://docs.openchamber.dev/worktrees/), [contrato del control](https://github.com/openchamber/openchamber/blob/main/packages/web/server/lib/openchamber-control/DOCUMENTATION.md). Contrastar operaciones y parámetros con el catálogo local, no con ejemplos de `main`.
