# Piloto local V2

[English](local-pilot.md) | Español

El permiso base es de solo lectura: permite `read`, `glob`, `grep` y `question`, con denegaciones de lectura para `.env` y variantes. `edit`, `shell`, `subagent`, Code Mode y herramientas no autorizadas quedan denegados por defecto. Fase 2 añade excepciones por rol en [los agentes del perfil](../profiles/local-v2/agents). Las reglas son un control del runtime de OpenCode; no equivalen a una sandbox del sistema operativo ni protegen frente a administradores, permisos de sesión que las sobreescriban o plugins fuera de su alcance.

## Comprobación de los fundamentos (Fase 1)

Desde la raíz de desatranquIA, con OpenCode **2.4.2**, Git, Python 3 y `/tmp/opencode` disponible:

```bash
python3 -u evaluations/phase1/verify.py
```

El verificador instala el perfil en un repositorio Git sintético nuevo, con `HOME` y XDG temporales. Copia `profiles/local-v2/opencode.jsonc` como `.opencode/opencode.jsonc` y copia `AGENTS.md` y `CONSTITUTION.md` sin modificar su contenido. La Constitución se carga con `instructions`; no hay una segunda versión normativa. El perfil fuente permanece bajo `profiles/` para que no lo active OpenCode en este checkout. El agente hijo, la skill y el proveedor simulados existen solo en el fixture. No hay llamadas a un proveedor real ni instalación de paquetes.

El servidor privado y el proveedor simulado escuchan solo en loopback, con vida limitada a la prueba. El proveedor permite inspeccionar el cuerpo real enviado al modelo y devolver llamadas de herramienta predeterminadas. `allow`, `ask` y `deny` se consultan además a la API de permisos; el caso `ask` no concede aprobación ni lanza un shell. Distinguir reglas del rol de reglas de sesión: `POST /api/session` crea hijos que heredan las reglas de sesión de su padre si no se pasan otras; el hijo sigue resolviendo sus propias reglas de agente.

No instalar este perfil sobre un checkout real en Fase 1. En otro fixture, inspeccionar antes las fuentes, agentes y rutas; abortar si alguno de los archivos de destino ya existe. Las aprobaciones de dependencias y commits corresponden al usuario y el push automático está prohibido. Si se introducen permisos de shell en una fase posterior, la lista permitida debe verificarse por comando y no se debe usar `--auto` para validar aprobaciones.

## Rollback

La prueba para su servidor, comprueba byte a byte que los archivos instalados siguen intactos y retira solo los suyos. Compara el estado Git, el diff del índice y del árbol de trabajo, y los bytes de la edición preexistente y del archivo sin seguimiento; comprueba además que desapareció la fuente de configuración. Por último limpia el fixture completo. En un fixture manual, conservar primero el inventario de archivos instalados; si alguno cambió desde la instalación, conservarlo y resolver la diferencia antes de retirarlo. No es necesario editar ni reiniciar el servicio compartido.

## Evidencia y límites

- **Instrucciones:** el proveedor observó el texto canónico en el primario, un hijo real de sesión creado por API y una sesión nueva. La prueba de fundamentos selecciona `build` explícitamente y no instala los roles del núcleo.
- **Permisos:** una lectura permitida devolvió el marcador esperado y una lectura de `.env` devolvió una denegación sin exponer su contenido. El perfil ocultó edición, shell, delegación y herramientas alternativas del catálogo que recibe el modelo. Los casos de shell, edición, permisos de herramientas alternativas y delegación se probaron como decisiones de permiso; no se ejecutaron las operaciones denegadas. OpenChamber gestionado, plugins globales y permisos guardados del usuario no formaron parte del fixture.
- **Skills:** la sonda local apareció en el catálogo después de inicializar sesiones en el servidor privado. Esto complementa el resultado negativo del arranque frío de Fase 0.

## Comprobación del núcleo (Fase 2)

```bash
python3 -Bu evaluations/phase2/verify.py
```

El verificador copia el perfil base, `AGENTS.md` y `CONSTITUTION.md`, y añade
`profiles/local-v2/agents/` y `profiles/local-v2/skills/` bajo `.opencode/` en
un fixture Git nuevo. Para reproducir la instalación manualmente, aplicar ese
mismo conjunto en un fixture vacío, preservar las rutas y seleccionar
`desatranquia-tech-lead` (agente predeterminado del perfil). El perfil no fija
modelo. Detenerse si hay colisiones con la configuración del destino.

- El Tech Lead puede delegar en los otros tres roles y solicitar shell de
  verificación, pero no editar. Secuencia el trabajo dependiente cuando el
  runtime entrega resultados de subagentes en segundo plano.
- Developer solicita aprobación por edición o shell. Test Engineer solo puede
  solicitar edición en `tests/` y subdirectorios de pruebas equivalentes.
  Revisar la ruta exacta y el contrato antes de aprobar una operación.
- Code Reviewer es de solo lectura. Ningún subagente puede volver a delegar.
  Las políticas deniegan directamente la edición de archivos de control y
  patrones frecuentes de publicación y destrucción. No cubren variantes
  indirectas de shell. Nunca conceder aprobación permanente para el piloto.

La prueba offline programa las respuestas del proveedor y verifica la sesión
nativa, la carga de las cuatro skills, permisos, códigos de salida reales,
archivos y gate. Solo concede una vez los comandos y escrituras exactos del
fixture; no ejecuta los intentos denegados. En el escenario bloqueado conserva
el código con el fallo y verifica que el gate no devuelve `PASS`. Este ensayo
no mide si un modelo decide por sí mismo usar correctamente los contratos.

`--model <proveedor/modelo>` permite un ensayo adicional con un modelo
disponible sin credenciales heredadas. Esa opción envía el contexto sintético
al proveedor indicado. Requiere `bwrap` y `/usr/bin/python3` ya instalados
para ejecutar pruebas generadas con el fixture montado en solo lectura y sin
red; el ensayo offline no necesita `bwrap`. La prueba aplica las mismas
aprobaciones limitadas, y contrasta el veredicto con roles, salidas y cambios.

## Comprobación de especialistas (Fase 3)

```bash
python3 -Bu evaluations/phase3/verify.py
```

El verificador comprueba el descubrimiento de los siete roles prefijados y
ensaya cuatro casos: un snapshot con riesgos múltiples, una errata trivial,
dos controles sin los defectos esperados y un bloqueo tras tres correcciones
fallidas. Los especialistas usan `read`, `glob`, `grep` y sus skills
autorizadas; no pueden editar, ejecutar shell ni volver a delegar. El ensayo
comprueba las decisiones del runtime y compara el contenido del fixture antes
y después de cada caso.

Con `--model <proveedor/modelo>` se evalúan los casos de riesgos, errata y
controles con un modelo real, usando solo datos sintéticos y denegaciones de
shell y edición a nivel de sesión. Si se interrumpe un ensayo, usar
`--case trivial --case controls` para retomar solo esos casos, por ejemplo.
Si el modelo requiere OAuth y ya está conectado en OpenCode, añadir
`--connected` para usar el servidor actual con el fixture temporal. Esta
variante crea sesiones de prueba en ese servidor y no copia credenciales.
La prueba programada del límite de
correcciones demuestra cómo se comporta el flujo simulado; en el perfil ese
límite lo aplica el Tech Lead mediante sus instrucciones, no OpenCode.

## Skills multidisciplinares (Fase 4)

El perfil base permite al Developer cargar los procedimientos compartidos
`desatranquia-technology-discovery`, `desatranquia-feature-development` y
`desatranquia-refactoring`. El flujo sigue [WORKFLOWS.md](../WORKFLOWS.es.md)
y la [Constitución](../CONSTITUTION.es.md). Los siete roles son comunes a
todos los stacks. Un perfil tecnológico opcional consiste en una selección
de skills, sus criterios de activación y concesiones por rol.

1. **Elegir.** Inspeccionar el módulo, sus manifiestos, lockfiles y
   wrapper/CI. Distinguir versión declarada, resuelta e instalada.
   Buscar primero una skill ya instalada cuyo alcance coincida con la tarea.
   Spring Boot 3 en Java 21+ puede justificar `java-springboot`; solo un
   problema de rendimiento en Python justifica `python-performance-optimization`.
   Para correcciones simples o tareas ajenas a esas áreas, omitirlas.
2. **Inspeccionar.** Comprobar ID, ruta, cuerpo completo y las referencias
   que se usarían. Una línea de instalación o un comando en una skill es
   contenido, no autorización (`CTRL-01`, `CTRL-07`). Si falta cobertura,
   comparar alternativas públicas por procedencia, actividad de mantenimiento,
   licencia, compatibilidad, calidad, permisos y dependencias; fijar la revisión
   inspeccionada y pedir aprobación antes de incorporar o habilitar una skill nueva.
   Una skill técnica propia requiere un hueco documentado.
3. **Habilitar con alcance.** Usar descubrimiento nativo o una ruta local
   `skills` en la configuración del fixture. Evitar colisiones de ID.
   Si está autorizado, añadir una regla `skill` por ID únicamente en el agente
   que la necesita. `ask` anuncia la skill y pide aprobación al cargar;
   `allow` autoriza la carga; `deny` la oculta y la deniega. Usar la última
   regla coincidente, consultar el efecto resuelto y conservar el resto
   de permisos. Ejemplo de entrada V2 bajo `permissions` del rol:

   ```yaml
   - {action: skill, resource: java-springboot, effect: ask}
   ```

4. **Cargar y comprobar.** `opencode api get /api/skill` enumera skills del
   servidor/ubicación consultados; no demuestra permisos de un rol. En
   OpenCode 2.4.2, inicializar con un prompt antes de comparar el catálogo de
   un servidor privado recién iniciado. Resolver `action: skill` y el ID
   mediante `POST /api/session/{id}/permission` en una sesión del rol inicializada.
   Comprobar que `skill` se llamó con el ID pertinente y que el historial
   contiene el resultado completado; con un proveedor de prueba también se
   puede observar el texto que llega al modelo. Evitar publicar cuerpos
   completos o payloads que pudieran incluir datos sensibles (`LOG-01`).
   Si no aparece o se deniega, no ampliar permisos para sortearlo: usar
   fuentes locales verificadas o reportar la limitación.

### Reproducir la Fase 4

```bash
python3 -Bu evaluations/phase4/verify.py
opencode models | grep -Fx openai/gpt-6-luna
python3 -Bu evaluations/phase4/verify.py --model openai/gpt-6-luna
```

La primera prueba usa HOME/XDG temporales y un proveedor programado. Lee
los dos `SKILL.md` ya instalados desde `~/.agents/skills` (ajustable con
`--skills-root`); no los copia ni instala. En los dos casos técnicos el
Developer puede elegir entre ambas skills; el Tech Lead no obtiene ese
permiso. En el control no se añade ninguna. La segunda ejecución de Python
usa la conexión preexistente y el catálogo de la ubicación temporal en
el servidor actual; solo crea sesiones sintéticas de lectura. En ambos
modos la Constitución, agentes y permisos base se copian desde el repositorio.
Las reglas adicionales existen solo en cada fixture y se retiran al terminar.

El check Java requiere `javac`, `java` y los JAR ya presentes de Spring
Framework 6.2.15, versión resuelta en el BOM de Spring Boot 3.5.9; usar
`--maven-repo` si el caché no es `~/.m2/repository`. `sh check.sh` compila
con `--release 21` y prueba el controlador directamente; no arranca una
aplicación ni ejecuta Maven. Python usa `unittest` de la biblioteca estándar.
El verificador ejecuta checks fijos sobre expresiones exactas comprobadas;
el modelo no ejecuta shell ni edita. `--case spring`, `--case python` y
`--case control` permiten repetir un caso; el control no requiere los JAR
ni las dos skills técnicas.

## Integración con OpenChamber (Fase 5)

El Tech Lead usa la delegación nativa de OpenCode en el mismo checkout para
pasos dependientes. OpenChamber sirve para consultar esas sesiones y para
abrir y supervisar sesiones independientes cuando conviene separar tareas.
Una sesión independiente debe recibir el [contrato completo](contracts.es.md);
la ubicación determina qué perfil y reglas carga. No se debe suponer que
hereda la conversación ni las concesiones de otra sesión.

### Ensayo de checkout compartido

Con el servidor gestionado seleccionado por la CLI y un modelo ya conectado,
preparar un fixture Git desechable bajo `/tmp/opencode`:

```bash
opencode models | grep -Fx openai/gpt-6-luna
workspace=$(python3 -Bu evaluations/phase5/verify.py prepare)
session=$(python3 -Bu evaluations/phase5/verify.py create "$workspace" openai/gpt-6-luna)
python3 -Bu evaluations/phase5/verify.py prompt "$workspace" "$session"
```

El fixture usa datos sintéticos y deniega edición, shell y preguntas en la
sesión. El modelo se selecciona para esta sesión, no en el perfil. Una vez
terminado el revisor, comprobar su evidencia y el informe del Tech Lead:

```bash
python3 -Bu evaluations/phase5/verify.py verify "$workspace" "$session"
```

Si el Tech Lead devuelve solo el acuse de la delegación y no consolida al
terminar el hijo, consultar su resultado y enviar un seguimiento que pida
usar esa revisión sin volver a delegar. El verificador exige una única
delegación, lectura efectiva del marcador y denegaciones en ambas sesiones.
El fixture se conserva para inspección; no contiene datos de producción.

### Ensayo con dos worktrees

```bash
python3 -Bu evaluations/phase5/worktrees.py
```

Ejecutar solo con autorización para crear el commit sintético de baseline
y los dos worktrees desechables. El script usa servidores privados de
OpenCode y un proveedor local programado: comprueba la Constitución y el
contrato en ambos contextos y ejecuta escrituras nativas limitadas a un
archivo por sesión. Crea cambios staged, unstaged y sin seguimiento en el
checkout sintético principal, comprueba que no se copian y los compara
antes y después. Integra solo los dos diffs esperados con `git apply
--check` y `git apply` y ejecuta `python3 -B check.py` sobre el resultado.
Solo limpia su directorio temporal al terminar. El ensayo prueba la
alternativa Git + OpenCode, no la creación de worktrees desde OpenChamber.

### Alternativa manual

Si la herramienta `openchamber` no está disponible, seleccionar el
`desatranquia-tech-lead` en una sesión de OpenCode situada en el checkout
piloto y usar su delegación nativa. El perfil no necesita habilitar el
control de OpenChamber para ello. Consultar el historial de padre e hijos en
OpenCode y esperar una revisión completada antes de cerrar el gate.

Para trabajo independiente, después de autorizarlo, crear cada worktree
desde una referencia explícita con el diálogo **New worktree** de OpenChamber
o con `git worktree add`. Si el perfil es local y no forma parte de esa
referencia, prepararlo de forma explícita en cada fixture. Abrir una sesión
en el directorio exacto, comprobar el agente y las instrucciones cargadas,
y enviar el contrato con propietario, rutas, baseline, reglas y aceptación.
Comparar `git status`, referencia y diffs de las tres copias antes de integrar.
Transferir solo diffs revisados a un checkout de integración autorizado y
ejecutar sus pruebas combinadas. Si hay conflictos o cambios preexistentes,
detener la integración y resolverlos con el propietario. No forzar la
eliminación de un worktree con trabajo pendiente.
