# Contratos operativos

[English](contracts.md) | Español

Usar los siguientes campos como plantilla. La [Constitución](../CONSTITUTION.es.md#definition-of-done) contiene la Definition of Done canónica y [WORKFLOWS.md](../WORKFLOWS.es.md) las reglas de coordinación y severidad.

## Delegación

- **Tarea:** ID, rol responsable, objetivo y baseline exacto (checkout, cambios previos y estado de pruebas).
- **Alcance:** rutas de escritura autorizadas, exclusiones y propietario único por conjunto de archivos. Indicar explícitamente si es de solo lectura.
- **Restricciones:** IDs de reglas aplicables, referencias, dependencias, aprobaciones concedidas y condiciones de escalado.
- **Contexto:** el mapa de contexto del Explorer, si existe, pasado tal cual (`context_map`). Los destinatarios lo reutilizan y verifican solo los hechos de los que depende su tarea.
- **Aceptación:** criterios con identificador, resultado esperado y método de verificación.
- **Respuesta:** estado (`completed`, `failed`, `blocked` o `partial`), cambios, decisiones, evidencia por criterio, desviaciones y trabajo pendiente. `completed` no equivale a `PASS`.

### Mapa de contexto

El Explorer responde al Tech Lead con este mapa. No es un veredicto: la primera línea es `CONTEXT MAP` y nunca empieza por `PASS`, `FAIL`, `BLOCKED` ni `INCONCLUSIVE`. El Explorer es de solo lectura, así que el estado del checkout lo aporta el Tech Lead y un comando que identificó se informa como no ejecutado.

```
CONTEXT MAP
SCOPE: <pregunta y rutas inspeccionadas>
CHECKOUT: <estado aportado por el Tech Lead, o no observado>
STACK: <componente; versiones declaradas / resueltas / observadas, cada una con su fuente>
AFFECTED FILES: <ruta - motivo>
TESTS: <ubicación de tests y framework>
BASELINE COMMAND: <comando - fuente - identificado, no ejecutado>
BUILD AND CI: <scripts y pipelines>
DEPENDENCIES: <manifiestos, lockfiles, licencia>
RISKS: <riesgo - evidencia - especialista sugerido, o none>
UNKNOWNS: <lo que no pudo determinarse>
```

## Revisión independiente

- **Entrada:** diff o snapshot concreto, baseline, contrato, criterios y resultados del implementador.
- **Hallazgo:** ID, severidad P0–P3, ubicación, evidencia, impacto, corrección propuesta y si bloquea (`blocking: yes|no`). Para un incumplimiento bloqueante, citar la regla constitucional que lo describe directamente.
- **Salida:** el bloque de veredicto siguiente. No editar. Si cambia el diff, volver a revisar las partes afectadas.

### Bloque de veredicto

El Code Reviewer, el Performance Reviewer, el Security Reviewer y el Architect abren su informe con el mismo bloque, y el veredicto es la primera línea, de modo que el Tech Lead lee todos los veredictos en un único formato. Las etiquetas se mantienen en inglés.

```
VERDICT: PASS | FAIL | INCONCLUSIVE
SNAPSHOT: <diff, commit o estado de archivos revisado>
FINDINGS:
- <ID> <P0–P3> <ubicación> — rule: <ID de regla o none> — blocking: yes|no
  evidence: <qué se observó>
  impact: <efecto observable>
  fix: <corrección propuesta>
MISSING EVIDENCE: <verificaciones que no fue posible hacer, o none>
```

- `PASS` exige que no haya hallazgos bloqueantes ni evidencia obligatoria faltante. Un bloqueo da `FAIL`; la evidencia obligatoria faltante da `INCONCLUSIVE`. Mantener separado el defecto demostrado de la evidencia faltante.
- El Architect añade `RECOMMENDATION` y `ALTERNATIVES` antes de `FINDINGS`; el Security Reviewer redacta los valores sensibles en `evidence`.
- Una revisión sin hallazgos escribe `FINDINGS: none`.

## Gate y entrega

- **Veredicto:** `PASS`, `FAIL`, `INCONCLUSIVE` o `BLOCKED`; indicar cambios y aceptación por criterio.
- **`BLOCKED`:** añadir siempre `Decision needed:` con la pregunta concreta para el usuario, las opciones y la consecuencia de cada una. Un `BLOCKED` sin ello está incompleto.
- **Registro de delegaciones:** listar cada delegación como `(rol, tarea, snapshot)`. No repetir una sobre el mismo snapshot salvo que el informe diga por qué: el snapshot cambió o la ejecución anterior falló por motivos de infraestructura.
- **Evidencia:** comando, entorno y referencia al resultado; incluir código de salida si se ejecutó. Diferenciar fallos del cambio, fallos del baseline y pruebas no ejecutadas.
- **Cierre:** contrastar el resultado del agente con el candidato y las verificaciones. Conservar cada bloqueo pendiente con ubicación, impacto y regla aplicable; distinguirlo de la evidencia faltante. Aplicar la Definition of Done antes de otorgar `PASS`. El usuario conserva las decisiones de dependencias, commits y publicación.
