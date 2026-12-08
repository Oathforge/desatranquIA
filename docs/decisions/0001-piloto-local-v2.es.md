# ADR 0001 — Piloto local con OpenCode V2

[English](0001-piloto-local-v2.md) | Español

- Fecha: 2026-11-28
- Estado: aprobado para Fase 1 el 2026-11-29; alcance limitado al piloto sintético.

## Decisión

Construir el perfil para OpenCode 2.4.2 con sintaxis V2 nativa. Validarlo primero en un repositorio Git sintético desechable, fuera del checkout de trabajo, con configuración y datos de usuario temporales. Mantener en el repositorio fuente los artefactos del perfil local cuando corresponda; en Fase 1 no activarlos globalmente ni resolver colisiones sobrescribiendo definiciones.

Usar IDs `desatranquia-<rol>` y, al incorporar skills propias, `desatranquia-<skill>`. Aunque el inventario activo no mostró colisiones, prefijar reduce el riesgo al trasladar el perfil; el coste es un nombre más largo en el selector. Verificar también el inventario y las rutas del entorno de destino. La fuente canónica será [CONSTITUTION.md](../../CONSTITUTION.es.md): referenciarla desde `instructions` y usar `AGENTS.md` para pautas del repositorio y ubicación de la fuente, sin duplicar las normas. Si el runtime no entrega la referencia en algún flujo, probar una alternativa reproducible antes de habilitarlo.

La delegación interna será nativa de OpenCode, con lista de roles explícita y permiso propio por rol. OpenChamber aportará supervisión y, cuando se valide, sesiones independientes y worktrees; si no está disponible, el núcleo seguirá funcionando con OpenCode y los worktrees podrán gestionarse manualmente bajo autorización. No fijar modelo ni incorporar infraestructura adicional.

## Límites y amenazas

- **Edición por vías alternativas:** denegar `edit` a los roles de solo lectura y denegar `shell` y herramientas alternativas salvo necesidad verificada. Una regla de OpenCode no es un límite de escritura del sistema operativo; un build, plugin o herramienta con acceso al sistema puede escribir. Probar con marcadores sintéticos y comparar estado antes y después.
- **Publicación, destrucción y dependencia no autorizada:** aplicar permisos conservadores y revisión del diff, incluidos manifiestos y lockfiles. Los patrones de shell y las instrucciones no garantizan bloquear push ni mutaciones indirectas. Para una prohibición fuerte, exigir ausencia de credenciales de escritura y aislamiento de red/credenciales que cubra las herramientas del perfil; el fixture usará un remoto sintético sin red. Si el límite necesario no se acredita, mantener el piloto sintético y no habilitarlo sobre repositorios reales.
- **Precedencia, contexto e inyección:** probar reglas coincidentes, configuración externa, herramientas gestionadas y permisos propios de cada hijo. Verificar entrega efectiva de la Constitución y transmitir el contrato explícitamente. Los datos leídos no autorizan ejecutar instrucciones; no usar secretos ni repositorios históricos para verificar.

## Prueba y rollback de Fase 1

1. **Constructor — descubrimiento.** Preparar un Git sintético con baseline y un cambio ajeno simulado. Registrar fuentes y agentes con `opencode debug config --standalone` y `opencode debug agents --standalone`; contrastar con el entorno gestionado mediante consultas de solo lectura. Si hay conflicto de ID o fuente, detener la activación hasta resolverlo. En modo aislado no reutilizar datos ni permisos guardados del usuario.
2. **Constructor — reglas y herramientas.** Usar sesiones de prueba de OpenCode para demostrar recepción de una regla identificable por ID y su procedencia en primario, hijo y sesión nueva. Usar el endpoint de entradas de instrucciones solo si ofrece evidencia suficiente; complementar con evidencia de sesión. Probar `allow`, `ask`, `deny`, última coincidencia, denegación de delegación y permisos distintos entre padre e hijo. No usar `--auto`. Cubrir edición directa, shell y otras herramientas expuestas con acciones sintéticas inocuas; registrar evento o decisión más efecto verificable en el fixture. Un mensaje del agente no es evidencia. Investigar el hallazgo de skills antes de depender de ellas; separar descubrimiento de activación.
3. **Constructor — reversibilidad.** Inventariar las rutas propias antes de instalar, guardar baseline y respaldo de cualquier archivo preexistente cuya modificación se autorice. Desactivar la configuración local y retirar solo archivos del piloto que sigan intactos o restaurar únicamente los respaldos que correspondan; si hubo cambios posteriores, detenerse y preservar ambos estados. Repetir inventario y comparar hash/diff con el baseline, incluido el cambio ajeno simulado. La limpieza del fixture desechable no requiere tocar el checkout, el servicio compartido ni los datos del usuario.

Alternativas descartadas para el piloto: instalación global (mayor radio de impacto y rollback más arriesgado); compatibilidad doble V1/V2 desde el inicio (duplica verificación sin una instalación V1 objetivo); control de OpenChamber para toda delegación (acoplaría el núcleo a una capacidad opcional).
