---
name: desatranquia-error-handling
description: Check failure contracts, error propagation, cancellation and resource cleanup.
---

# Error handling

Map the normal and failure paths, including early returns, exceptions and
cancellation. Identify who propagates the cause and who releases each resource.
Check for false success, repeated logging and retries that cannot help. Report
the failing path, observable impact and a check that distinguishes correct
behavior from an infrastructure failure.
