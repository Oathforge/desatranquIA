# Contratos operativos

[English](contracts.md) | Español

Usar los siguientes campos como plantilla. La [Constitución](../CONSTITUTION.es.md#definition-of-done) contiene la Definition of Done canónica y [WORKFLOWS.md](../WORKFLOWS.es.md) las reglas de coordinación y severidad.

## Delegación

- **Tarea:** ID, rol responsable, objetivo y baseline exacto (checkout, cambios previos y estado de pruebas).
- **Alcance:** rutas de escritura autorizadas, exclusiones y propietario único por conjunto de archivos. Indicar explícitamente si es de solo lectura.
- **Restricciones:** IDs de reglas aplicables, referencias, dependencias, aprobaciones concedidas y condiciones de escalado.
- **Aceptación:** criterios con identificador, resultado esperado y método de verificación.
- **Respuesta:** estado (`completed`, `failed`, `blocked` o `partial`), cambios, decisiones, evidencia por criterio, desviaciones y trabajo pendiente. `completed` no equivale a `PASS`.

## Revisión independiente

- **Entrada:** diff o snapshot concreto, baseline, contrato, criterios y resultados del implementador.
- **Hallazgo:** ID, severidad P0–P3, ubicación, evidencia, impacto, corrección propuesta y si bloquea. Para un incumplimiento bloqueante, citar la regla constitucional que lo describe directamente.
- **Salida:** `PASS`, `FAIL` o `INCONCLUSIVE`; indicar verificaciones que faltan. No editar. Si cambia el diff, volver a revisar las partes afectadas.

## Gate y entrega

- **Veredicto:** `PASS`, `FAIL`, `INCONCLUSIVE` o `BLOCKED`; indicar cambios y aceptación por criterio.
- **Evidencia:** comando, entorno y referencia al resultado; incluir código de salida si se ejecutó. Diferenciar fallos del cambio, fallos del baseline y pruebas no ejecutadas.
- **Cierre:** contrastar el resultado del agente con el candidato y las verificaciones. Conservar cada bloqueo pendiente con ubicación, impacto y regla aplicable; distinguirlo de la evidencia faltante. Aplicar la Definition of Done antes de otorgar `PASS`. El usuario conserva las decisiones de dependencias, commits y publicación.
