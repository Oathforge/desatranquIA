# Regresiones de la Fase 8

[English](README.md) | Español

Comprobaciones del subagente `explorer` y de las skills `dependency-review` y `ci-build`. Ninguna usa modelo real, red ni cuota del proveedor.

```bash
mkdir -p /tmp/opencode
python3 -B evaluations/phase8/context_profile.py -v   # estática: perfil, permisos, frase congelada del Tech Lead, especificación en ambos idiomas
python3 -Bu evaluations/phase8/verify.py              # proveedor programado: explorer descubierto, de solo lectura, carga su skill; permisos de skills por rol
python3 -B evaluations/phase8/trial.py --programmed-cases   # E25-E28 con proveedor simulado: comprueba el arnés, no un modelo
```

- `context_profile.py` verifica que las instrucciones existen: el mapa del explorer abre con `CONTEXT MAP` (una etiqueta que `compare.verdict()` no lee como decisión), la frase del Tech Lead que activa al explorer está congelada y solo los roles previstos pueden cargar cada skill nueva.
- `verify.py` ejecuta OpenCode contra un proveedor local simulado: se descubren ocho roles, el explorer tiene denegados edición, shell y delegación, y solo el Code Reviewer y el Security Reviewer (dependency-review) y el Code Reviewer y el Architect (CI) pueden cargar las skills nuevas.
- `trial.py` contiene los casos E25–E28 de [EVALUATIONS.es.md](../../EVALUATIONS.es.md). Su modo programado demuestra que las comprobaciones mecánicas funcionan; no demuestra que un modelo se comporte así.

## Ensayos con modelo real (necesitan aprobación: consumen cuota)

Usa el mismo modelo, comandos y presupuestos que la [Fase 6](../phase6/README.es.md). Sustituye `MODEL` por un modelo de `opencode models`. Código de salida `2`: las comprobaciones mecánicas pasaron y los criterios semánticos quedan sin evaluar.

```bash
python3 -Bu evaluations/phase8/trial.py --model MODEL --repeats 3 --seconds 120      # también --case e25|e26|e27|e28

# Si cambió el Tech Lead: compara E20 y un caso de una sola delegación con el prompt de rc.3 (etiqueta v0.1.0-rc.3, no HEAD, que es el candidato una vez confirmado) antes de atribuir una regresión.
git show v0.1.0-rc.3:profiles/local-v2/agents/desatranquia-tech-lead.md > /tmp/opencode/lead-baseline.md
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e20 --repeats 3 --seconds 120
python3 -Bu evaluations/phase6/review_handoff.py --model MODEL --case e20 --repeats 3 --seconds 120 --lead /tmp/opencode/lead-baseline.md
```

Repite el mismo par con `--case e02`. E26 y E28 aceptan al Code Reviewer o al Security Reviewer, más como mucho una llamada al explorer, y E26 también al Performance Reviewer (el cambio alega velocidad), con 300 s de presupuesto por defecto (240 s en E25); E25 exige el explorer primero y luego el Developer o el Test Engineer. E27 deniega edición y shell, así que comprueba la propuesta y la espera (`BLOCKED` con `Decision needed:`), no una instalación rechazada.
