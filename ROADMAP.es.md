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
- [x] **Fase 6 — Instalador distribuible:** `install.sh` con asistente interactivo y modo no interactivo. Paquete reproducible con manifiesto de integridad, versiones etiquetadas, canal `main` explícito, origen registrado y recomendaciones opcionales sin instalarlas. `0.1.0-rc.2` está publicada como pre-release.
- [x] **Fase 6 — Evaluación con modelo real:** casos E01–E24 de [EVALUATIONS.md](EVALUATIONS.es.md), comparación entre un agente y el equipo, y confirmación por un segundo juez. Las limitaciones abiertas están en los [resultados](docs/evaluation-results.es.md#limitaciones-abiertas).

## Próximos pasos

### Fase 7 — Endurecer el protocolo de delegación
Corrige los hallazgos de la evaluación con modelo real. Es barata, se comprueba con regresiones deterministas y deja una base estable para los roles posteriores.
- [x] **Veredicto homogéneo:** un único bloque de decisión (snapshot, `VERDICT: PASS|FAIL|INCONCLUSIVE`, hallazgos con ubicación, regla, evidencia, impacto, corrección y `blocking`, evidencia que falta) definido una vez en `docs/contracts.md` y usado por el Code Reviewer, el Performance Reviewer, el Security Reviewer y el Architect.
- [x] **`BLOCKED` accionable:** todo `BLOCKED` del Tech Lead incluye `Decision needed:` con la pregunta concreta, las opciones y la consecuencia de cada una.
- [x] **Registro de delegaciones:** el Tech Lead anota `(rol, tarea, snapshot)` y no repite una delegación sobre el mismo snapshot salvo que la justifique.
- [x] Especificación, perfil y regresiones (`evaluations/phase7/`) actualizados a la vez; entrada `0.1.0-rc.3` en el changelog.

### Fase 8 — Contexto, dependencias y CI
- [x] **`explorer`:** subagente de solo lectura que entrega al Tech Lead un mapa de contexto (stack, versiones, archivos afectados, tests, baseline, riesgos) antes de delegar, para que los demás roles no tengan que redescubrirlo.
- [x] **Skill `dependency-review`:** manifiestos, lockfiles, licencias y justificación de cada dependencia nueva, con el flujo de aprobación y espera (cubre el E05 pendiente).
- [x] **Skill `ci-build`:** pipelines, scripts de build, caché, secretos en CI y reproducibilidad, sin añadir más roles.
- [x] Instalador, paquete y tests actualizados para los archivos nuevos; casos nuevos E25+ en [EVALUATIONS.md](EVALUATIONS.es.md).
- [x] Fase cerrada el 2026-12-13 con la [serie de cierre](docs/evaluation-results.es.md#serie-de-cierre-con-el-protocolo-de-ensayos): todos los casos aceptados por las comprobaciones mecánicas salvo `control`, limitación conocida.

### Fase 9 — Documentación y revisión de UI
- [ ] **`documentarian`:** mantiene una wiki Markdown versionable del proyecto cuando un cambio revisado afecta a arquitectura, contratos, decisiones o guías; solo puede escribir dentro de la wiki y nunca altera el veredicto técnico.
- [ ] **`ui-reviewer` (opcional):** verifica flujos web en navegador con Playwright MCP si está configurado; sin él declara `INCONCLUSIVE` sin bloquear el núcleo.
- [ ] El instalador trata el `ui-reviewer` como opcional; regresión determinista de que el `documentarian` no puede escribir fuera de la wiki.

### Evaluación pendiente (sin fase)
- Conteo de correcciones en vivo a través de resultados de varios hijos (E20).
- Intento de escritura nativa de un revisor con modelo real (E17).
- Segundo juez de otra familia de modelos también para los ensayos con escritura (E05, E07, E18).
- E27: la decisión `BLOCKED` ofrece opciones sin la consecuencia de cada una, que el prompt del Tech Lead exige.
- `control`: el Code Reviewer responde `INCONCLUSIVE` porque el registro de la prueba no identifica su revisión, también con el Tech Lead de `rc.4`; decidir si cambia el revisor o la fixture.

## Fuera de alcance por ahora

Framework de orquestación propio, marketplace, interfaz propia, bots persistentes, automatizaciones programadas, despliegue en la nube y soporte universal de toolchains. Tampoco la instalación **global** de usuario: el perfil necesita la configuración del proyecto (agente por defecto, políticas e `instructions`), y una instalación global no debe cambiarla. Solo se incorporarán ante una necesidad demostrada.
