# Lifecycle and resource ownership

The composition root owns construction and wiring. Each resource-owning adapter documents acquisition, use, release, cancellation, failure, and shutdown behavior.

Readiness must not be reported before required dependencies are ready. Shutdown must stop new work, cancel or drain in-flight work according to its contract, release acquired resources, and report incomplete cleanup. Imports must not start the application, perform I/O, connect to a terminal, mutate persistent state, or create background work.
