<div align="center">
  <img src="./assets/banner.webp" alt="desatranquIA" width="500" />

  <h1>DesatranquIA</h1>

  <p>
    <strong>Multi-Agent Software Engineering Ecosystem</strong>
  </p>

  <p>
    Built for OpenCode &amp; OpenChamber by
    <a href="https://github.com/Oathforge">Oathforge</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/OpenCode-Compatible-333333" alt="OpenCode" />
    <img src="https://img.shields.io/badge/OpenChamber-Compatible-16a34a" alt="OpenChamber" />
    <img src="https://img.shields.io/badge/Status-In%20Development-orange" alt="Status" />
  </p>

  <p><a href="README.md">English</a> | Español</p>
</div>

<hr />

> Ecosistema multiagente de ingeniería de software para OpenCode y OpenChamber. Menos atascos, más rigor técnico.

**Estado:** candidato local `0.1.0-rc.4`, pendiente de revisión y con el gate de publicación abierto. El perfil de ocho roles y su instalador se han probado en fixtures desechables. Consulta los [resultados y límites](docs/evaluation-results.es.md), el [roadmap](ROADMAP.es.md) y el [changelog](CHANGELOG.es.md).

## Objetivos

Entregar software correcto, mantenible, eficiente, seguro, idiomático y verificable. Automatizar la coordinación sin sustituir el criterio humano en decisiones de alto impacto. Ser independiente del lenguaje, proveedor LLM y framework. Java y Spring Boot serán perfiles opcionales, no requisitos del núcleo.

## Documentación

| Archivo | Propósito |
|---|---|
| [CONSTITUTION.md](CONSTITUTION.es.md) | Normas de ingeniería y autonomía con identificadores estables |
| [AGENT-DESIGN.md](AGENT-DESIGN.es.md) | Roles, skills, contratos, permisos e integración |
| [WORKFLOWS.md](WORKFLOWS.es.md) | Protocolos de ejecución y quality gates |
| [ROADMAP.md](ROADMAP.es.md) | Estado y próximos pasos |
| [EVALUATIONS.md](EVALUATIONS.es.md) | Evaluaciones de agentes y regresiones |
| [docs/evaluation-results.md](docs/evaluation-results.es.md) | Resultados de las evaluaciones y limitaciones |
| [docs/local-pilot.md](docs/local-pilot.es.md) | Permisos, pilotos reproducibles y alternativa a OpenChamber |

Cada documento tiene su versión en inglés (el mismo nombre sin `.es`), que es la principal. La Constitución que se instala en los proyectos es la inglesa.

## Arquitectura

```mermaid
flowchart TD
    U[Usuario] --> TL[Tech Lead]
    C[Engineering Constitution] -.-> TL
    C -.-> S[Estándares compartidos]
    TL --> A[Architect]
    TL --> D[Developer]
    TL --> T[Test Engineer]
    TL --> R[Code Reviewer]
    TL --> P[Performance Reviewer]
    TL --> X[Security Reviewer]
    TL --> EX[Explorer]
    S -.-> A & D & T & R & P & X
    EX -.->|mapa de contexto| TL
    A & D & T & R & P & X --> Q[Quality Gate coordinado por Tech Lead]
    Q -->|Verificado| E[Entrega]
    Q -->|Hallazgos| TL
```

OpenCode proporciona los agentes, permisos, instrucciones y skills. OpenChamber proporciona la interfaz de supervisión, sesiones y worktrees. desatranquIA aporta las políticas, protocolos, perfiles y evaluaciones. No se necesita un framework externo de orquestación para la primera versión.

| Agente | Responsabilidad | Activación |
|---|---|---|
| Tech Lead | Clasificar, planificar, delegar, verificar y escalar | Siempre |
| Architect | Diseño, contratos, trade-offs y límites | Cambios complejos |
| Developer | Implementación y refactorización | Cambios de código |
| Test Engineer | TDD, regresiones y verificación funcional | Cambios de comportamiento |
| Code Reviewer | Revisión independiente de diseño, código y tests | Cambios relevantes |
| Performance Reviewer | Complejidad, I/O, recursos y mediciones | Riesgo de rendimiento |
| Security Reviewer | Seguridad, privacidad y permisos | Cambios sensibles |
| Explorer | Mapa de contexto de solo lectura (stack, versiones, tests, baseline, riesgos) antes de delegar | Falta de contexto |

## Principios

- Clean Architecture pragmática: aplicar límites y dependencias adecuadas al problema, no replicar capas por dogma.
- SOLID, DRY, Clean Code, Fail Fast, nomenclatura expresiva y ausencia de valores mágicos de negocio.
- Buenas prácticas idiomáticas del lenguaje, gestión de errores explícita, logging útil y eficiencia proporcional al volumen esperado.
- TDD cuando sea viable, tests de regresión, unitarios y de integración; evitar mocks innecesarios.
- No añadir dependencias sin aprobación, no modificar fuera del alcance, no hacer push automático y documentar desviaciones.
- Verificar con herramientas deterministas; una afirmación de un agente no es una prueba.

## Flujo adaptativo

```mermaid
flowchart TD
    U[Petición] --> C{Complejidad y riesgo}
    C -->|Trivial| D[Developer]
    C -->|Moderado| P[Plan y criterios de aceptación]
    C -->|Complejo| A[Architect y plan]
    A --> H{Decisión de alto impacto?}
    H -->|Sí| O[Aprobación humana]
    H -->|No| P
    O --> P
    P --> T[TDD e implementación]
    D --> Q[Verificación proporcional]
    T --> R[Revisión independiente y especialistas según riesgo]
    R --> Q
    Q --> G{Quality Gate}
    G -->|PASS| F[Entrega con evidencias]
    G -->|FAIL y quedan intentos| T
    G -->|Bloqueo o límite| E[Escalar al usuario]
```

## TDD multiagente

```mermaid
sequenceDiagram
    participant L as Tech Lead
    participant T as Test Engineer
    participant D as Developer
    participant R as Code Reviewer
    L->>T: Contrato y criterios de aceptación
    T->>T: RED - comprobar fallo esperado
    T-->>L: Evidencia RED
    L->>D: Implementar comportamiento
    D->>D: GREEN y REFACTOR
    D-->>L: Diff y resultados
    L->>R: Revisar código y tests
    R-->>L: Hallazgos y veredicto
    alt Hay hallazgos bloqueantes
        L->>D: Corregir y volver a verificar
    else Sin bloqueos
        L->>L: Quality Gate y entrega
    end
```

## Estrategia de workspace

```mermaid
flowchart LR
    subgraph Shared[Workspace compartido]
        L1[Tech Lead] --> T1[Test Engineer]
        T1 --> D1[Developer]
        D1 --> R1[Reviewer]
        T1 & D1 & R1 -.-> W[Checkout único]
    end
    subgraph Isolated[Worktrees aislados]
        L2[Tech Lead] --> A2[Tarea A]
        L2 --> B2[Tarea B]
        A2 --> W1[Worktree A]
        B2 --> W2[Worktree B]
        W1 & W2 --> I[Integración controlada]
    end
```

Por defecto, usar subagentes y un checkout compartido, con escrituras secuenciales o disjuntas. Aislar tareas realmente independientes o implementaciones alternativas; no hacer merge automáticamente sin política de integración y pruebas. Usar sesiones independientes de OpenChamber cuando deban ser visibles y gestionadas por el usuario; no confundirlas con la delegación interna de OpenCode.

## Quality Gate

```mermaid
flowchart TD
    D[Diff candidato] --> V[Verificación determinista]
    D --> R[Revisión semántica]
    V --> B[Build, lint, tipos, tests, análisis]
    R --> S[Diseño, requisitos, errores, logs, eficiencia]
    B & S --> G{Cumple Constitution y DoD?}
    G -->|Sí| P[PASS]
    G -->|No| F[FAIL y corrección]
    G -->|Evidencia insuficiente| I[INCONCLUSIVE]
```

No existe una puntuación que compense un defecto bloqueante. Los hallazgos deben incluir evidencia, impacto, regla y corrección propuesta.

## Roadmap

```mermaid
flowchart LR
    P0[0. Descubrimiento] --> P1[1. Fundamentos]
    P1 --> P2[2. Núcleo multiagente]
    P2 --> P3[3. Especialistas]
    P3 --> P4[4. Skills y lenguajes]
    P4 --> P5[5. OpenChamber y worktrees]
    P5 --> P6[6. Evaluación y distribución]
```

## Instalar en un proyecto

`install.sh` descarga el paquete de una versión etiquetada y comprueba su suma SHA-256 y su manifiesto de integridad antes de ejecutar nada. Después delega en `scripts/install-local.py`. Instala en el proyecto que indiques (ámbito local), nunca usa `sudo` y no toca la configuración global. Descárgalo, revísalo y ejecútalo por separado:

```bash
curl -fsSLO https://github.com/Oathforge/desatranquIA/releases/download/v0.1.0-rc.4/install.sh
less install.sh
sh install.sh                     # asistente: proyecto, agentes, previsualización y confirmación
```

Sin terminal, indica el ámbito de forma explícita:

```bash
sh install.sh --target ~/src/mi-proyecto --agents opencode --dry-run
sh install.sh --target ~/src/mi-proyecto --agents opencode --yes
sh install.sh uninstall --target ~/src/mi-proyecto --yes
```

- **Origen:** por defecto, la versión fijada en el script. Puedes pedir otra con `--version vX.Y.Z`. `--channel main` es el canal de desarrollo: resuelve un único commit de `main` y lo descarga con Git. `--commit SHA` fija un commit concreto y `--package FILE` usa un paquete local, que debe tener `FILE.sha256` al lado. El inventario (`.desatranquia-local/manifest.json`) registra la versión o el commit instalado.
- **Integridad:** el script rechaza el paquete si la suma no coincide, si un archivo no cuadra con el manifiesto, si hay archivos de más o si la versión no es la pedida. En ese caso no escribe nada en el proyecto. El canal `main` no tiene una suma publicada: el manifiesto solo detecta corrupción, no alteraciones en origen.
- **Retirada:** `uninstall` usa el mismo rollback que el instalador local y conserva los archivos editados y ajenos.
- **Recomendaciones:** al terminar, el script sugiere [RTK](https://github.com/rtk-ai/rtk), [CodeGraph](https://github.com/colbymchenry/codegraph), [Context7](https://github.com/upstash/context7) y [Playwright MCP](https://github.com/microsoft/playwright-mcp). No instala ni activa ninguna.

La instalación global de usuario queda fuera de esta versión: el perfil depende de la configuración del proyecto (`default_agent`, políticas e `instructions`).

### Publicar una versión

La publicación es automática. Cuando un commit llega a `main`, el workflow [`release.yml`](.github/workflows/release.yml) lee `DESATRANQUIA_VERSION` de `install.sh`. Si esa versión ya tiene release, no hace nada: nunca sobrescribe una publicación. Si no la tiene, pasa los tests del instalador, genera el paquete del commit exacto y crea la release y su etiqueta. Las notas salen de la sección correspondiente del CHANGELOG, y las versiones con sufijo (`-rc.N`) se marcan como prerelease.

Para publicar una versión nueva, en el mismo PR:

1. Sube `DESATRANQUIA_VERSION` en `install.sh`.
2. Actualiza la versión en la URL de descarga de este README (y de su versión inglesa) y en la cabecera de `install.sh`.
3. Añade su sección `## X.Y.Z…` al CHANGELOG (y a su copia en español).

Para generar el paquete en local, desde un árbol limpio:

```bash
python3 -B scripts/build-package.py --version v0.1.0-rc.4 --output dist/
```

Se obtienen `desatranquia-<versión>.tar.gz` (reproducible, con solo los archivos de instalación, `VERSION` y `MANIFEST.sha256`), su `.sha256` e `install.sh`.

## Instalar y retirar en un fixture local

Desde la raíz del candidato, en Linux con Git, Python y OpenCode disponibles:

```bash
fixture=$(mktemp -d /tmp/opencode/desatranquia-demo-XXXXXX)
git init -q "$fixture"
python3 -B scripts/install-local.py install --target "$fixture" --dry-run
python3 -B scripts/install-local.py install --target "$fixture" --yes
python3 -B scripts/install-local.py install --target "$fixture" --yes
(cd "$fixture" && opencode debug agents --standalone)
python3 -B scripts/install-local.py rollback --target "$fixture" --dry-run
python3 -B scripts/install-local.py rollback --target "$fixture" --yes
```

Selecciona el agente de código con `--agents opencode`, `--agents claude-code` o `--agents all` (también `opencode,claude-code`). En una terminal, si omites `--agents`, el instalador muestra un menú de selección múltiple; sin terminal usa `opencode`. Para Claude Code genera `.claude/agents/` (subagentes con `tools` y `skills` derivados del perfil), `.claude/skills/`, `.claude/rules/desatranquia-constitution.md` (la Constitución, cargada automáticamente) y `.claude/settings.json` (agente por defecto `desatranquia-tech-lead` y reglas `deny` equivalentes a las del perfil). Se ejecuta con `claude` en el proyecto. Limitaciones conocidas: Claude Code no restringe por ruta la herramienta de edición de un subagente (el límite de `desatranquia-test-engineer` a `tests/` queda como instrucción, no como control), y las skills de cada rol se precargan completas. La selección de agentes se fija en la instalación: para cambiarla, ejecuta antes `rollback`. Este soporte está probado solo con los tests de instalación; falta validarlo con una sesión real de Claude Code.

La repetición de `install` verifica la instalación intacta y termina sin escribir. El instalador conserva `AGENTS.md` y los agentes/skills ajenos; copia `CONSTITUTION.md` desde el original canónico y la carga mediante `instructions`. Guarda un respaldo de los archivos del perfil y el inventario de propiedad en `.desatranquia-local/`; no guarda credenciales ni copia la configuración existente. `--yes` confirma la operación sobre ese destino. Una instalación en un proyecto real debe aprobarse y revisarse por separado.

Durante un piloto autorizado, abre OpenCode en el directorio del fixture y selecciona `desatranquia-tech-lead`. Selecciona el modelo en la sesión. En OpenChamber Web también puedes abrir el proyecto y observar las subtareas del Tech Lead. Revisa el contrato, las rutas y los comandos antes de conceder permisos puntuales.

Ejemplo: «Implementa la paginación de clientes sin modificar el contrato público existente. Aplica TDD y comprueba que no se introducen consultas N+1». El usuario no debería tener que repetir las reglas globales.

### Solución de problemas

- **Colisiones:** el instalador aborta si ya existe configuración local de OpenCode, `CONSTITUTION.md` o una ruta de perfil en conflicto. No fusiona JSON/JSONC ni reemplaza archivos idénticos de origen desconocido. Usa un fixture limpio o revisa la integración manualmente. Antes de un piloto real, inspecciona también fuentes globales o de directorios padres: la detección del instalador es local y por rutas conocidas.
- **Rollback incompleto:** si hay archivos reemplazados, editados o entradas ajenas en el inventario, el rollback retira las copias propias intactas y devuelve código `1`. Conserva los archivos ajenos y el respaldo. Previsualiza, revisa los conflictos y, si corresponde, mueve esos archivos a rutas que quieras conservar antes de repetir. `--dry-run` no escribe; omitir `--yes` en una operación que cambiaría archivos devuelve código `2`.
- **Instalación interrumpida:** tras publicarse el inventario, ejecuta primero `rollback --dry-run` y, tras revisarlo, `rollback --yes`; vuelve a ejecutar `install` solo cuando el destino esté limpio. Opera con el fixture cerrado a ediciones concurrentes. El instalador usa enlaces duros y bloqueo del directorio entre sus propias ejecuciones; requiere que el destino y el inventario estén en el mismo sistema de archivos compatible.
- **Perfil no visible:** comprueba el directorio exacto con `opencode debug config --standalone` y `opencode debug agents --standalone`. Si falta OpenChamber, usa [delegación nativa en OpenCode](docs/local-pilot.es.md#alternativa-manual).

```bash
python3 -B evaluations/phase6/test_install.py -v
python3 -B evaluations/phase6/test_install_agents.py -v
python3 -Bu evaluations/phase6/no_push.py
```

## Decisiones iniciales propuestas

Un orquestador, ocho roles finales, hasta tres tareas concurrentes y hasta tres ciclos de corrección por tarea; estos límites son políticas iniciales ajustables, no capacidades garantizadas del runtime. Prompts en inglés; el Tech Lead responde en el idioma de la petición del usuario. Commits solo previa aprobación (propuesta conservadora); push automático prohibido. Revisiones independientes para cambios relevantes. No fijar modelos hasta conocer disponibilidad y costes. No introducir dependencias de infraestructura salvo aprobación.

## Compatibilidad y fuentes

Consultar y comprobar la versión instalada antes de generar configuración: la sintaxis de permisos y agentes ha cambiado entre versiones. Validar carga real y comportamiento, no solo JSON válido. Documentación consultada el 28-11-2026:

| Componente | Alcance verificado |
|---|---|
| OpenCode | CLI y servidor **2.4.2**; perfil V2 y ocho roles en Linux. Otras versiones y plataformas pendientes. |
| Instalador | **Python 3.14.10** en Linux; biblioteca estándar, enlaces duros y bloqueo `flock`. Git **2.56.1** se usó en los fixtures. |
| OpenChamber | Web y CLI **2.8.1** en Fase 5 (versión exacta del daemon sin certificar). Opcional para el núcleo. |
| Java y Playwright | Opcionales, usados en verificaciones específicas de fases anteriores; no requeridos para instalar, retirar o usar el núcleo. |

- [OpenCode: agentes](https://opencode.ai/docs/agents/)
- [OpenCode: configuración](https://opencode.ai/docs/config/)
- [OpenCode: reglas](https://opencode.ai/docs/rules/)
- [OpenCode: skills](https://opencode.ai/docs/skills/)
- [OpenChamber: Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/)
- [OpenChamber: Worktree Sessions](https://docs.openchamber.dev/worktrees/)
- [Implementación del control de agentes](https://github.com/openchamber/openchamber/blob/main/packages/web/server/lib/agent-tool/DOCUMENTATION.md)

Los seis diagramas Mermaid de este README y el de `WORKFLOWS.md` se renderizaron a SVG con un bundle local de Mermaid y Chromium; la [evaluación de Fase 6](evaluations/phase6/README.es.md) contiene el comando. La representación del futuro hosting queda por comprobar.
