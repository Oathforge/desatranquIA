# Changelog

[English](CHANGELOG.md) | Español

## 0.1.0-rc.5 — 2026-12-12

- Corrección: el Tech Lead podía omitir el explorer tras leer él mismo un proyecto desconocido. Ahora delega en el explorer antes de leer las fuentes cuando se pide un cambio no trivial sin indicar el stack y el comando de tests. No llama al explorer para decidir si corregir, continuar o cerrar una tarea.
- E26 admite al Performance Reviewer ante un cambio justificado por velocidad, con 300 s de presupuesto por defecto.
- Los ensayos con modelo real siguen un [protocolo](EVALUATIONS.es.md#protocolo-de-ensayos-con-modelo-real): casos seleccionados por los archivos cambiados, regla secuencial de repetición y registro versionado (`evaluations/run_trials.py`). Los casos de la fase 8 rechazan ahora un rol llamado dos veces.

## 0.1.0-rc.4 — 2026-12-09

- Nuevo subagente de solo lectura `desatranquia-explorer`: devuelve un mapa de contexto (`CONTEXT MAP`: stack, versiones, archivos afectados, tests, comando de baseline, riesgos) antes de delegar. El Tech Lead lo invoca una vez cuando se desconoce el stack, los archivos afectados o el comando de tests y pasa el mapa en el contrato de delegación (`context_map`). No tiene shell, edición ni delegación. El perfil pasa a ocho roles.
- Nueva skill `desatranquia-dependency-review` (Code Reviewer, Security Reviewer): manifiestos, lockfiles, licencias, justificación de cada dependencia nueva y flujo de aprobar-y-esperar antes de instalar (`CTRL-01`).
- Nueva skill `desatranquia-ci-build` (Code Reviewer, Architect): pipelines, scripts de build, caché, secretos en CI y reproducibilidad. El perfil pasa a catorce skills.
- Nuevos casos E25–E28 en [EVALUATIONS.es.md](EVALUATIONS.es.md) y regresiones en `evaluations/phase8/`; los tests que contaban siete roles ahora cuentan ocho. El instalador y el paquete no necesitaron cambios de código.
- Ensayos con modelo real ejecutados ([resultados](docs/evaluation-results.es.md#serie-de-la-fase-8-explorer-skills-de-dependencias-y-ci)): sin regresión en E20/E02; E25 y E26 tienen puntos abiertos con `gpt-6.2-sol`.
- Ningún informe puede repetir el valor de un secreto, y el Test Engineer ya no recarga el descubrimiento de tecnología cuando se le delega un mapa de contexto.
- Corregidos errores de los arneses: la comprobación de reparto de E26–E28 rechazaba la llamada permitida al explorer, agotar el presupuesto llamaba a un endpoint inexistente, no se detectaba el veredicto de un segundo informe y la de worktrees de la Fase 5 tenía una carrera en la primera migración de la base de datos.

## 0.1.0-rc.3 — 2026-12-09

- Veredicto homogéneo: el Code Reviewer, el Performance Reviewer, el Security Reviewer y el Architect abren su informe con el mismo bloque (`VERDICT: PASS|FAIL|INCONCLUSIVE` como primera línea, `SNAPSHOT`, `FINDINGS` con `blocking`, `MISSING EVIDENCE`). Está definido en los [contratos](docs/contracts.es.md#bloque-de-veredicto) y escrito en línea en cada agente, porque `docs/` no se instala en los proyectos.
- `BLOCKED` accionable: el Tech Lead indica `Decision needed:` con la pregunta, las opciones y la consecuencia de cada una.
- Registro de delegaciones: el Tech Lead anota `(rol, tarea, snapshot)` y no repite una delegación sobre el mismo snapshot sin motivo.
- Nueva regresión estática `evaluations/phase7/protocol_profile.py`. Aún no evaluado con un modelo real.

## 0.1.0-rc.2 — 2026-12-08

- `install.sh` descargable: asistente interactivo y modo no interactivo con `--target` explícito. Descarga la versión fijada, `--version`, el canal `--channel main` (un único commit), `--commit` o un `--package` local. Verifica la suma SHA-256 y el manifiesto antes de ejecutar el paquete, delega en `scripts/install-local.py`, no usa `sudo` y termina con recomendaciones opcionales que no instala.
- `scripts/build-package.py` genera el paquete reproducible de la release (solo archivos de instalación, `VERSION` y `MANIFEST.sha256`), su suma e `install.sh`.
- `install-local.py --source` registra en el inventario la versión o el commit instalado.
- Publicación automática: al llegar a `main`, el workflow `release.yml` crea la release de la versión fijada si aún no existe, con el paquete, su suma e `install.sh`.
- La instalación global de usuario queda fuera de alcance.
- Documentación en inglés, con copias en español (`*.es.md`). La Constitución que se instala en los proyectos pasa a estar en inglés.
- Mensajes del instalador, del empaquetador y del workflow de publicación en inglés.
- El Tech Lead responde en el idioma de la petición del usuario (antes la política documentada era el español); las etiquetas de veredicto, los IDs de reglas y los contratos siguen en inglés.

## 0.1.0-rc.1 — 2026-11-29 (candidato local)

- Perfil local de OpenCode V2 con siete roles, doce skills compartidas y Constitución canónica. Java, OpenChamber y Playwright son opcionales.
- Instalador y retirada con previsualización, confirmación, detección de colisiones, respaldo e inventario. El rollback conserva archivos editados, reemplazados y ajenos.
- Regresiones deterministas, ensayos con modelo conectado, comparación mono/multi y verificación Mermaid reproducibles. Consulta los [resultados de evaluación](docs/evaluation-results.es.md) y sus limitaciones.
- Candidato para revisión local; sin publicación ni certificación de release estable.
