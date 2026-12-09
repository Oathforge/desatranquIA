# Regresiones de la Fase 7

[English](README.md) | Español

Comprobaciones estáticas del protocolo de delegación: el bloque de veredicto común a los cuatro revisores, `Decision needed:` en todo `BLOCKED` y el registro de delegaciones. Solo leen el perfil y los contratos; no usan modelo, red ni cuota del proveedor.

```bash
python3 -B evaluations/phase7/protocol_profile.py -v
```

Verifican que las instrucciones existen, no que un modelo las siga. Eso requiere un ensayo con modelo real, que necesita aprobación (véase la [Fase 6](../phase6/README.es.md)).
