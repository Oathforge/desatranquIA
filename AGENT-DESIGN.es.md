# Diseño de agentes y configuración

[English](AGENT-DESIGN.md) | Español

## Estructura del repositorio

```text
desatranquIA/
├── README.md
├── CONSTITUTION.md
├── AGENT-DESIGN.md
├── WORKFLOWS.md
├── EVALUATIONS.md
├── ROADMAP.md
├── AGENTS.md                 # instrucciones para agentes que trabajan en este repo
├── *.es.md                   # copias en español de la documentación
├── install.sh                # instalador descargable de una versión publicada
├── profiles/                 # perfil distribuible por versión (agents/, skills/, opencode.jsonc)
├── scripts/                  # instalación, empaquetado, validación y rollback
├── evaluations/              # fixtures sintéticos, verificadores y ensayos
└── docs/
    ├── decisions/            # ADRs
    ├── compatibility.md
    ├── contracts.md
    ├── local-pilot.md
    └── evaluation-results.md
```

No crear carpetas vacías por anticipado. La ruta definitiva se ajustará tras verificar las reglas de descubrimiento de la versión instalada. El perfil global podrá distribuir `AGENTS.md`, `opencode.json`, `agents/` y `skills/` a la ubicación de configuración real del usuario, sin sobrescribir nunca configuración existente; por ahora la instalación global queda fuera de alcance (véase el [roadmap](ROADMAP.es.md#fuera-de-alcance-por-ahora)). Mantener una única fuente canónica, generar los artefactos runtime reproduciblemente y validar su contenido.

## Contrato común de agente

Cada archivo de agente define descripción útil para el enrutamiento, modo, permisos, responsabilidades, entradas, procedimiento, salida, límites, condiciones de escalado y skills pertinentes. Todos deben recibir las reglas canónicas y el alcance concreto. No fijar modelos por defecto; permitir overrides por perfil. No delegación recursiva por defecto. No confiar en que el contexto del padre se hereda íntegramente: transmitir objetivo, reglas, restricciones, evidencias y referencias necesarias.

### tech-lead (primary)

- Entrada: petición del usuario, estado del repositorio y reglas aplicables.
- Inspeccionar stack, versiones, instrucciones locales, diff inicial y herramientas. Clasificar riesgo; definir criterios medibles, plan y alcance. Aclarar incertidumbres materiales.
- Antes de planificar o implementar un cambio no trivial cuyo encargo no indique el stack y el comando de tests, pedir una vez al explorer, antes de leer las fuentes del proyecto, y pasar su mapa de contexto en cada delegación posterior. No llamarlo para decidir si corregir, continuar o cerrar una tarea.
- Delegar solo a roles permitidos; secuenciar dependencias; hasta tres tareas simultáneas si el runtime lo soporta. Asignar un propietario por conjunto de archivos.
- No escribir código de producción; puede mantener planificación mediante mecanismos controlados. Leer diffs, ejecutar verificaciones autorizadas y consolidar resultados.
- Gestionar aprobaciones, máximo inicial de tres ciclos de corrección y estados PASS/FAIL/INCONCLUSIVE/BLOCKED. No aprobar su propia excepción normativa. Todo `BLOCKED` indica la `Decision needed:` (pregunta, opciones, consecuencia). Llevar un registro de delegaciones `(rol, tarea, snapshot)` y no repetir una delegación sobre el mismo snapshot sin justificarlo.
- Salida: informe de entrega o bloqueo con criterios, evidencias, cambios, hallazgos, desviaciones y acciones pendientes, en el idioma de la petición del usuario; las etiquetas de veredicto, los IDs de reglas y los contratos se mantienen en inglés.
- Ningún informe repite el valor de un secreto, aunque parezca sintético: el Tech Lead, el Code Reviewer, el Security Reviewer y el explorer citan su ubicación y lo ocultan (LOG-01). El Developer y el Test Engineer omiten el descubrimiento de tecnología cuando se les ha delegado un mapa de contexto.

### explorer (subagent)

- Solo lectura: sin edición, sin shell y sin delegación. Solo lee archivos y carga `technology-discovery`.
- Lo invoca el Tech Lead cuando falta contexto, antes de delegar. Responde una pregunta sobre el checkout y no emite veredicto.
- Establecer stack, versiones declaradas/resueltas/observadas con sus fuentes, archivos afectados, ubicación de tests, comando de baseline, scripts de build y CI, dependencias y riesgos. Etiquetar lo que no pudo verificar; un comando identificado pero no ejecutado se informa como tal (TEST-07).
- Salida: un mapa de contexto que abre con la línea `CONTEXT MAP` (definido en [contratos](docs/contracts.es.md#mapa-de-contexto) y escrito en línea en el agente, porque `docs/` no se instala en los proyectos). El Tech Lead pasa el mapa en el contrato de delegación para que los demás roles no redescubran el contexto.

### architect (subagent)

- Analizar arquitectura existente, límites, contratos, dependencias y requisitos no funcionales; presentar alternativas y trade-offs.
- Proponer diseño mínimo suficiente, dirección de dependencias, estrategia de errores y riesgos; no imponer capas o patrones por costumbre.
- Señalar cambios incompatibles o que necesitan aprobación; no editar producción.
- Salida: propuesta de diseño, contratos, archivos esperados, riesgos, pruebas y ADR si procede (contenido propuesto, no escritura autónoma), abierta con el bloque de veredicto homogéneo.

### developer (subagent)

- Inspeccionar antes de implementar, cargar skills aplicables, reutilizar lo adecuado.
- Aplicar TDD según flujo; implementar mínimo comportamiento correcto, refactorizar sin ampliar alcance. Gestionar errores, recursos, logging, seguridad y eficiencia de forma idiomática.
- Ejecutar verificaciones autorizadas. No añadir dependencias ni modificar manifiestos con ese fin sin aprobación. No debilitar tests.
- Salida: archivos, resumen, decisiones, comandos y resultados, riesgos y criterios satisfechos.

### test-engineer (subagent)

- Derivar pruebas de requisitos y contratos, no de detalles internos; incluir casos límite, fallos y regresiones.
- Escribir solo tests, fixtures y soporte expresamente autorizado. Comprobar RED por causa esperada; distinguir problemas de entorno.
- Priorizar pruebas reales y fakes; mocks solo cuando aporten aislamiento útil. No ajustar expectativas para hacer pasar código defectuoso.
- Salida: matriz requisito/prueba, evidencia RED/GREEN, pruebas ejecutadas y huecos.

### code-reviewer (subagent)

- Independiente del implementador; evaluar diff y contexto relevante contra Constitución y criterios de aceptación.
- Revisar SOLID, DRY, Clean Code, idiomática, arquitectura, errores, logs, recursos, rendimiento, seguridad, tests y alcance.
- Buscar defectos concretos; no producir recomendaciones estilísticas sin valor ni inventar vulnerabilidades. No editar.
- Salida: el bloque de veredicto homogéneo (`SNAPSHOT`, `VERDICT: PASS|FAIL|INCONCLUSIVE`, hallazgos con ubicación, evidencia, impacto, propuesta y `blocking`, `MISSING EVIDENCE`); regla aplicable para cada incumplimiento bloqueante y verificaciones ausentes por separado.

### performance-reviewer (subagent)

- Activar ante consultas, grandes volúmenes, bucles críticos, I/O, concurrencia, latencia o memoria.
- Analizar complejidad, N+1, paginación, asignaciones, bloqueos, límites y fugas. Distinguir defecto demostrado, riesgo y mejora opcional.
- Proponer medición reproducible y comparar baselines cuando sea viable. No exigir optimización prematura ni inventar benchmarks. No editar producción.
- Salida: el bloque de veredicto homogéneo; una medición que no pudo tomarse va en `MISSING EVIDENCE`.

### security-reviewer (subagent)

- Activar ante autenticación, autorización, entradas externas, persistencia sensible, secretos, red o dependencias.
- Evaluar confianza, validación, inyección, exposición de datos, logging sensible y mínimo privilegio. Consultar versiones reales y avisos pertinentes cuando haga falta.
- No realizar pruebas contra sistemas externos sin autorización; usar entorno local sintético. No editar producción. Emitir evidencia y mitigación.
- Salida: el bloque de veredicto homogéneo con evidencia redactada; la incertidumbre va en `MISSING EVIDENCE`, no como defecto demostrado.

## Permisos y defensa en profundidad

| Capacidad | Tech Lead | Developer | Test Engineer | Explorer / Architect / Reviewers |
|---|---|---|---|---|
| Lectura del proyecto | Sí | Sí | Sí | Sí |
| Edición de producción | No | Dentro del alcance | No | No |
| Edición de tests | No | Según tarea | Dentro del alcance | No |
| Shell | Verificación autorizada | Comandos aprobados | Comandos aprobados | Lectura/verificación mínima según rol (ninguna para el Explorer) |
| Delegación | Lista explícita | No | No | No |
| Nuevas dependencias | Pedir aprobación | Pedir aprobación | Pedir aprobación | Proponer |
| Push | No | No | No | No |

Los límites de archivos por tarea no siempre pueden expresarse con permisos estáticos: usar aislamiento, revisión de diff y controles externos. Las restricciones de edición no son una sandbox si el shell puede escribir. Los permisos del hijo son independientes de los del padre; comprobar todos los roles y reglas de precedencia. Probar configuraciones con fixtures, no con repositorios reales.

Usar sintaxis de la versión instalada. Ejemplo orientativo V2 (NO copiar sin verificar esquema):

```yaml
---
description: Coordinates engineering tasks and enforces quality gates
mode: primary
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: developer
    effect: allow
---
```

En el perfil final incluir todos los roles autorizados. V1 usa otros nombres y formato; no mezclar esquemas. Verificar acción real de shell, acceso externo, herramientas personalizadas, skills y agentes. Configurar shell restrictivo con comandos de lectura y build/test conocidos, denegar push y operaciones destructivas; solicitar autorización en otros casos. Inspeccionar scripts antes de ejecutarlos. Para prohibición fuerte de push: credenciales sin escritura remota o aislamiento de red/credenciales; patrones `git push*` no bastan y pueden eludirse por scripts u otras herramientas. No prometer aislamiento inexistente. Revisar cambios en manifiestos y lockfiles, incluso sin comando de instalación. Proteger políticas globales y scripts de validación frente a modificaciones del agente de tarea. Si un control requerido no puede implementarse, documentar limitación, mitigación y bloquear despliegue si el riesgo es inaceptable.

## Skills

Una skill es un procedimiento o conocimiento reutilizable, no un agente ni un nuevo conjunto de políticas. Crear inicialmente una carpeta plana por skill con `SKILL.md` y frontmatter `name`/`description` compatible; comprobar descubrimiento. Prefijos opcionales para evitar colisiones.

| Skill | Contenido mínimo |
|---|---|
| software-design | Descubrimiento arquitectónico, alternativas, SOLID y contratos |
| clean-code | Cohesión, nombres, DRY, complejidad, idiomática |
| error-handling | Clasificación, validación, recuperación, recursos |
| observability | Niveles, contexto, correlación, privacidad y ruido |
| performance | Complejidad, consultas, I/O, concurrencia, medición |
| tdd | RED/GREEN/REFACTOR, regresiones y evidencias |
| feature-development | Requisitos, alcance, implementación, entrega |
| bug-fixing | Reproducir, causa raíz, regresión, corrección mínima |
| refactoring | Preservar comportamiento, baseline y cambios pequeños |
| code-review | Rúbrica, severidad y reporte estructurado |
| security-review | Trust boundaries, amenazas y mitigaciones |
| technology-discovery | Detectar manifiestos, versiones, convenciones y herramientas |
| dependency-review | Manifiestos, lockfiles, licencias, justificación de cada dependencia nueva y aprobar-y-esperar antes de instalar (Code Reviewer, Security Reviewer) |
| ci-build | Pipelines, scripts de build, caché, secretos en CI y reproducibilidad (Code Reviewer, Architect) |

Reutilizar skills técnicas instaladas o públicas revisadas antes de escribir una propia. Un perfil tecnológico opcional solo selecciona skills y sus criterios de activación; los roles y la Constitución siguen siendo comunes. Detectar versiones reales; no inventar APIs ni exigir herramientas no instaladas. Consultar [la guía de selección y comprobación del piloto](docs/local-pilot.es.md#skills-multidisciplinares-fase-4). No cargar todas en cada tarea.

## OpenChamber

Priorizar la herramienta nativa de subagentes de OpenCode para delegación interna. Usar el control de OpenChamber para sesiones independientes visibles por el usuario, especialmente worktrees; comprobar disponibilidad en el modo de despliegue y esquema real de la herramienta. No asumir que una sesión nueva hereda contexto, permisos o reglas. Si no está disponible, mantener el núcleo operativo con subagentes y creación manual de worktrees autorizados. No añadir SDK, MCP, bots ni scheduler al MVP. No automatizar merges, publicaciones o tareas persistentes sin necesidad y autorización.
