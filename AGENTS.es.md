# Instrucciones para agentes que trabajan en este repositorio

[English](AGENTS.md) | Español

Este repositorio contiene el perfil desatranquIA, no un proyecto que lo use. Aplica [CONSTITUTION.md](CONSTITUTION.es.md) también a tu propio trabajo y conserva sus IDs al razonar, revisar o registrar una desviación.

- **Fuente canónica:** el perfil vive en `profiles/local-v2/` (agentes, skills, `opencode.jsonc`). No crees un `.opencode/` en la raíz: se activaría en este checkout. Las especificaciones están en [AGENT-DESIGN.md](AGENT-DESIGN.es.md) y [WORKFLOWS.md](WORKFLOWS.es.md).
- **Cambios en roles o skills:** actualiza la especificación y el perfil a la vez, y ejecuta las regresiones deterministas de [evaluations/phase6/README.md](evaluations/phase6/README.es.md). Los ensayos con modelo real se ejecutan solo con aprobación, porque consumen cuota del proveedor.
- **Ensayos con modelo real:** ejecuta `evaluations/run_trials.py` como describe [EVALUATIONS.es.md](EVALUATIONS.es.md#protocolo-de-ensayos-con-modelo-real); no elijas los casos ni las repeticiones a mano.
- **Pruebas:** usa solo fixtures sintéticos y directorios temporales; nunca repositorios, credenciales ni datos reales (`CTRL-08`).
- **Límites:** no añadas dependencias, no modifiques configuración global y no hagas commits sin aprobación. Nunca hagas push (`CTRL-01`, `CTRL-02`).
- **Documentación:** el inglés es el idioma principal. Cada documento público tiene una copia en español (`*.es.md`); actualiza las dos a la vez.
- **Roadmap:** el trabajo pendiente está en [ROADMAP.md](ROADMAP.es.md).
