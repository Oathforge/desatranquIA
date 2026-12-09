# Changelog

[English](CHANGELOG.md) | Español

## Sin publicar (0.1.0-rc.3)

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
