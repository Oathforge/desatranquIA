# Protocolos operativos

[English](WORKFLOWS.md) | Español

## Inicio de cada tarea

1. Leer Constitución y reglas locales; identificar stack, versiones, herramientas y arquitectura. Si el stack, los archivos afectados o el comando de tests siguen sin conocerse en un cambio no trivial, el Tech Lead pide una vez al Explorer un mapa de contexto (ver [contratos](docs/contracts.es.md#mapa-de-contexto)) y lo reutiliza; los demás roles no lo redescubren.
2. Inspeccionar `git status` y diff inicial cuando exista Git; identificar cambios ajenos y baseline de pruebas relevante. No limpiar ni sobrescribir.
3. Definir objetivo, criterios de aceptación verificables, alcance permitido, exclusiones, restricciones, dependencias y riesgos.
4. Clasificar y elegir agentes/skills. Solicitar aclaración solo si afecta materialmente al resultado; no bloquear por preferencias menores.
5. Planificar tareas con propietarios y dependencias. Pedir aprobación antes de cambios de alto impacto o dependencias nuevas: el rol que necesita una la propone (necesidad, alternativas, licencia, versión) y no la instala ni edita manifiestos; el Tech Lead informa `BLOCKED` con `Decision needed:` y espera. Después solo se instala la versión aprobada.

| Tipo | Flujo mínimo |
|---|---|
| Trivial sin cambio funcional | Developer, verificación proporcional |
| Bug | Reproducción, TDD de regresión, Developer, revisión según impacto |
| Funcionalidad | Plan, TDD, Developer, Reviewer, quality gate |
| Refactor | Baseline, diseño si complejo, cambios pequeños, pruebas y revisión |
| Arquitectura / API incompatible | Architect, aprobación, implementación, revisión |
| Seguridad o rendimiento crítico | Flujo correspondiente + especialista |

## Estados y coordinación

```mermaid
stateDiagram-v2
    [*] --> Planned
    Planned --> Running
    Planned --> AwaitingApproval
    AwaitingApproval --> Running: aprobado
    AwaitingApproval --> Blocked: denegado o pendiente
    Running --> Verifying
    Verifying --> Passed: evidencia suficiente
    Verifying --> Correction: hallazgos
    Correction --> Running: quedan intentos
    Correction --> Blocked: límite alcanzado
    Verifying --> Inconclusive: falta evidencia
    Running --> Blocked: impedimento
    Passed --> [*]
```

Estado por tarea y sesión, no solo por mensaje. Inicialmente usar registros Markdown/YAML en el espacio de trabajo de planificación o sesión; no crear archivos en repositorios de usuario fuera del alcance autorizado. Máximo tres correcciones y tres tareas independientes simultáneas como política inicial, no como garantía técnica. No repetir una estrategia fallida sin diagnóstico; escalar antes si falta permiso, existe riesgo o no se progresa. No delegar la misma escritura a dos agentes; los revisores pueden leer el mismo snapshot estable en paralelo.

## Contrato de delegación (ejemplo)

```yaml
task:
  id: TASK-001
  parent: FEATURE-001
  objective: Implementar paginación de clientes
  scope:
    allowed_paths: [src/customers/, tests/customers/]
    excluded_paths: [deployment/]
  baseline: referencia del checkout y cambios preexistentes
  context_map: null # mapa del Explorer si existe; los destinatarios lo reutilizan
  dependencies: []
  constraints: [CTRL-01, CTRL-02, CTRL-03, PERF-01, TEST-01]
  relevant_skills: [technology-discovery, tdd]
  acceptance_criteria:
    - id: AC-01
      description: Respeta contrato público de paginación
    - id: AC-02
      description: No introduce consultas N+1
  verification:
    - Tests de contrato y casos límite
    - Medición o inspección verificable de consultas
  approvals: []
```

```yaml
result:
  task_id: TASK-001
  status: completed # completed | failed | blocked | partial
  summary: Implementación y validación realizadas
  modified_files: [] # rellenar realmente
  decisions: []
  evidence:
    - criterion: AC-01
      command: comando real ejecutado
      exit_code: null # reemplazar por resultado real, null si no se ejecutó
      outcome: not_run
      artifact: null
  deviations: []
  unresolved_issues: []
  known_limitations: []
```

Estos formatos son contratos propuestos; el implementador debe validar campos obligatorios y estados si los usa como datos. Un `completed` del worker no es un PASS global. No usar valores de ejemplo como evidencia real.

## TDD y revisión

Test Engineer define comportamiento y ejecuta RED; Developer implementa GREEN y REFACTOR; reejecutar tests. Para cambios pequeños, Developer puede asumir todo el ciclo. Guardar evidencia mínima con comando, código de salida y causa del fallo esperado. No considerar un error de infraestructura como RED válido. En refactor puro partir de tests verdes y conservar comportamiento. Si TDD no es viable, justificar y aplicar alternativa; no fingir historial.

Reviewer inspecciona diff final y contexto de contratos, con independencia del autor. Si modifica el código otro agente después de revisar, invalidar la aprobación para los cambios afectados. Clasificar hallazgos:

| Severidad | Criterio | Bloqueo |
|---|---|---|
| P0 | Pérdida de datos, vulnerabilidad grave, fallo crítico | Sí |
| P1 | Bug, regla MUST incumplida, regresión relevante | Sí |
| P2 | Problema de mantenibilidad o riesgo menor | Según impacto/regla |
| P3 | Sugerencia opcional | No |

```yaml
finding:
  id: REV-001
  severity: P1
  rule: ERR-02
  category: error-handling
  location: src/example.ts:84
  evidence: La excepción se captura y se devuelve éxito
  impact: El consumidor cree que la operación ha concluido
  recommendation: Propagar un error significativo en el límite correcto
  blocking: true
```

Todo revisor y especialista abre su informe con el mismo bloque de veredicto (`VERDICT: PASS|FAIL|INCONCLUSIVE` como primera línea, luego `SNAPSHOT`, `FINDINGS`, `MISSING EVIDENCE`), definido en [contratos](docs/contracts.es.md#bloque-de-veredicto). El revisor no modifica archivos. Si hay disputa, el Tech Lead pide evidencia adicional; no rebaja severidad para cerrar una tarea. El autor corrige, el revisor comprueba la corrección y se reejecutan gates afectados.

## Worktrees e integración

Checkout compartido por defecto para TDD y tareas dependientes. Worktree aislado si hay implementaciones alternativas o tareas de escritura independientes. Antes de crear: identificar rama/base exacta, cambios no comprometidos, rutas, permisos, estrategia de integración y limpieza. No copiar cambios ajenos implícitamente. No paralelizar tests que comparten recursos mutables sin aislamiento. Cada sesión recibe el contrato completo. Integrar únicamente con autorización apropiada, revisando diff y conflictos; ejecutar pruebas de integración sobre el resultado combinado. No borrar worktrees con cambios pendientes. Los merges que requieran commits siguen política de aprobación.

## Quality Gate y entrega

Ejecutar herramientas existentes: compilación, tests, lint, type checking, análisis estático, comprobaciones de arquitectura y seguridad según stack. No imponer herramientas nuevas sin aprobación; una regla automatizable debe tener preferencia sobre juicio LLM cuando sea posible. Comparar con baseline, registrar comando, salida relevante, exit code y cobertura del criterio. No usar solo porcentaje de cobertura ni puntuaciones agregadas. Un fallo nuevo bloquea; uno preexistente se documenta y puede impedir certificar el resultado. Si no hay herramienta o entorno, declarar NOT RUN y motivo; no presentar PASS si falta evidencia obligatoria.

Informe final:

```yaml
status: PASS # PASS | FAIL | INCONCLUSIVE | BLOCKED
decision_needed: # obligatorio si status es BLOCKED: pregunta, opciones y consecuencia de cada una
delegations: [] # (rol, tarea, snapshot); sin repetir sobre el mismo snapshot sin motivo
summary: resultado
acceptance: [] # criterio, estado y evidencia
changed_files: []
verification: [] # comandos, resultados y no ejecutados
review: [] # hallazgos y resolución
exceptions: [] # regla, justificación y autorización
limitations: []
pending_actions: []
remote_push: false
```

Mantener trazabilidad sin incluir secretos ni copiar datos sensibles. No generar commits ni pushes de forma implícita. La Definition of Done está en CONSTITUTION.md.
