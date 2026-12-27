# Desktop lifecycle

Desktop presentation owns windows, views, user interaction, and rendering. Windows-specific integration belongs to the Windows adapter. Application and domain layers remain independent of the GUI toolkit.

Startup, readiness, event-loop affinity, cancellation, shutdown, and recovery must be explicit. GUI operations execute only on supported threads. This scaffold does not approve a GUI framework or claim compatibility.
