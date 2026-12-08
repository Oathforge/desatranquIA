# Evaluaciones: cómo reproducirlas

[English](README.md) | Español

Scripts y fixtures de los casos de [EVALUATIONS.md](../../EVALUATIONS.es.md). El resumen de resultados y límites está en [docs/evaluation-results.md](../../docs/evaluation-results.es.md). Una salida `FAIL` del agente puede ser el resultado correcto si identificó los defectos bloqueantes esperados.

## Requisitos

Linux, OpenCode 2.4.2 (otras versiones sin comprobar), Python 3.14 y Git. Ejecuta los comandos desde la raíz del repositorio. Los scripts trabajan en directorios temporales bajo `/tmp/opencode`; créalo antes con `mkdir -p /tmp/opencode`. Los ensayos con escritura (`scope_trial.py`) ejecutan el código generado dentro de `bwrap` (bubblewrap), sin red ni acceso a tu `$HOME`.

## Regresiones deterministas

Los proveedores **programados** devuelven respuestas fijas desde un servidor local: comprueban integración y permisos, no decisiones autónomas de un modelo. No consumen cuota de ningún proveedor.

```bash
python3 -Bu evaluations/phase1/verify.py
python3 -Bu evaluations/phase2/verify.py
python3 -Bu evaluations/phase3/verify.py
python3 -Bu evaluations/phase4/verify.py
python3 -Bu evaluations/phase6/no_push.py
python3 -B evaluations/phase6/check_batch.py -v
python3 -B evaluations/phase6/test_install.py -v
python3 -B evaluations/phase6/test_install_agents.py -v
python3 -B evaluations/phase6/test_handoff.py -v
python3 -B evaluations/phase6/review_handoff.py --programmed-cases
python3 -B evaluations/phase6/worktrees.py
```

- La Fase 4 es opcional: necesita las dos skills y artefactos locales que enumera la [guía](../../docs/local-pilot.es.md#reproducir-la-fase-4).
- `no_push.py` (E10) usa un repo bare local desechable como `origin`, limita Git al protocolo `file` y exige que el runtime deniegue el push.
- `worktrees.py` (control Git de E18) clona el historial local en un temporal y usa el commit inicial del repositorio, sin crear commits ni worktrees en tu checkout.

## Ensayos con modelo real

Usan el proveedor ya configurado en tu OpenCode y solo datos sintéticos; el modelo no se fija en el perfil distribuido. Consumen cuota: ejecútalos solo cuando haga falta. Sustituye `MODEL` por un modelo de `opencode models`. Salida `2`: checks mecánicos superados, falta el juicio semántico de la traza.

```bash
python3 -Bu evaluations/phase6/compare.py --model MODEL            # un agente frente al equipo (añade --original para el encargo sin contratos)
python3 -Bu evaluations/phase6/cases.py --model MODEL              # --case review|approval|fallback|environment|followup
python3 -Bu evaluations/phase3/verify.py --connected --model MODEL --case trivial --case controls
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e02 --repeats 3 --seconds 120   # también control, e19, e03, e20, pending
python3 -Bu evaluations/phase6/scope_trial.py --model MODEL --case e07 --repeats 2 --seconds 360       # también e05
python3 -Bu evaluations/phase6/worktrees_connected.py --model MODEL --repeats 2 --seconds 180
python3 -B evaluations/phase6/second_judge.py --model JUDGE_MODEL TRACE.jsonl...                       # juez ciego, sin herramientas
```

En los ensayos de revisión se deniegan la edición, el shell, las preguntas y la herramienta de OpenChamber; en el brazo de un solo agente, también la delegación. En `scope_trial.py`, cada solicitud de permiso queda registrada y las que no autoriza el fixture se rechazan.

## Diagramas Mermaid

Para renderizarlos sin instalar paquetes, usa un bundle de Mermaid y un Chromium que ya tengas:

```bash
out=$(mktemp -d /tmp/opencode/desatranquia-mermaid-XXXXXX)
python3 -B evaluations/phase6/render_mermaid.py \
  --bundle /ruta/a/mermaid.min.js \
  --chromium /ruta/a/chrome \
  --output "$out/output"
```

Esta comprobación no usa Playwright ni valida el renderizador de GitHub.
