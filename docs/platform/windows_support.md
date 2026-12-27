# Windows support

Windows is the required desktop platform. Exact supported editions, architectures, and minimum build must be recorded only after compatibility validation and approval.

Operating-system APIs belong behind `adapters.windows`. Platform-specific behavior must not leak into domain packages. Compatibility claims require reproducible tests on the declared Windows matrix.
