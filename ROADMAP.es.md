# Roadmap

[English](ROADMAP.md) | Español

desatranquIA se construye por fases pequeñas y verificables; la documentación se refiere a ellas como «Fase N». Una fase se da por cerrada solo con evidencia reproducible ([resultados de evaluación](docs/evaluation-results.es.md)); «verificada» se refiere al alcance probado y no implica una versión estable.

## Hecho

- [x] **Fase 0 — Descubrimiento y diseño:** compatibilidad con OpenCode V2 comprobada, instalación local por proyecto como piloto ([ADR 0001](docs/decisions/0001-piloto-local-v2.es.md), [compatibilidad](docs/compatibility.es.md)).
- [x] **Fase 1 — Constitución y permisos:** normas con IDs estables cargadas mediante `instructions`, permisos por defecto de solo lectura, denegación de push y de comandos destructivos, contratos de delegación ([contracts](docs/contracts.es.md)).
- [x] **Fase 2 — Núcleo multiagente:** Tech Lead, Developer, Test Engineer y Code Reviewer, con flujo RED → GREEN → revisión independiente → verificación.
- [x] **Fase 3 — Especialistas por riesgo:** Architect, Performance Reviewer y Security Reviewer, activados solo cuando la tarea presenta ese riesgo.
- [x] **Fase 4 — Skills multidisciplinares:** doce skills compartidas con selección bajo demanda, validadas en Python, Spring y un control sin skills técnicas.
- [x] **Fase 5 — OpenChamber y worktrees:** sesiones visibles y tareas paralelas aisladas en worktrees de Git, con alternativa manual cuando no hay control nativo.
- [x] **Fase 6 — Instalador local:** previsualización, confirmación, detección de colisiones, respaldo, idempotencia y retirada sin pérdida de archivos ajenos.
- [x] **Fase 6 — Instalador distribuible:** `install.sh` con asistente interactivo y modo no interactivo. Paquete reproducible con manifiesto de integridad, versiones etiquetadas, canal `main` explícito, origen registrado y recomendaciones opcionales sin instalarlas. Falta publicar la primera release.
- [x] **Fase 6 — Evaluación con modelo real:** casos E01–E24 de [EVALUATIONS.md](EVALUATIONS.es.md), comparación entre un agente y el equipo, y confirmación por un segundo juez. Las limitaciones abiertas están en los [resultados](docs/evaluation-results.es.md#limitaciones-abiertas).

## Próximos pasos

### Ampliación del equipo
| Mejora | Descripción |
|---|---|
| `explorer` | Subagente de solo lectura que entrega al Tech Lead un mapa de contexto (stack, versiones, archivos afectados, tests, baseline) antes de delegar, para que los demás roles no tengan que redescubrirlo |
| `documentarian` | Mantiene una wiki Markdown versionable del proyecto cuando un cambio revisado afecta a arquitectura, contratos, decisiones o guías; nunca altera el veredicto técnico |
| `ui-reviewer` (opcional) | Verifica flujos web en navegador con Playwright MCP si está configurado; sin él declara `INCONCLUSIVE` sin bloquear el núcleo |
| Skills `dependency-review` y `ci-build` | Revisión de manifiestos, lockfiles y licencias; y de CI y builds, sin añadir más roles |
| Registro de delegaciones | Evita delegar dos veces la misma tarea sobre el mismo snapshot |
| Veredicto homogéneo | Mismo formato de decisión para el Code Reviewer y los especialistas |
| `BLOCKED` accionable | El Tech Lead formula de forma explícita la decisión que necesita del usuario |

### Evaluación pendiente
- Dependencia realmente necesaria: petición de aprobación y espera antes de instalar.
- Conteo de correcciones en vivo a través de resultados de varios hijos.
- Segundo juez de otra familia de modelos también para los ensayos con escritura.

## Fuera de alcance por ahora

Framework de orquestación propio, marketplace, interfaz propia, bots persistentes, automatizaciones programadas, despliegue en la nube y soporte universal de toolchains. Tampoco la instalación **global** de usuario: el perfil necesita la configuración del proyecto (agente por defecto, políticas e `instructions`), y una instalación global no debe cambiarla. Solo se incorporarán ante una necesidad demostrada.
