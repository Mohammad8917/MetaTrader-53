# Dependency boundaries

Allowed direction: `domain` has no dependency on outer layers; `application` may depend on domain and its own ports; `adapters` implement owned contracts and isolate external APIs; `presentation` calls application contracts but does not implement domain policy; `bootstrap` imports concrete components to wire the application.

Prohibit static import cycles, domain-to-GUI/Windows/terminal/persistence dependencies, duplicated authoritative logic or state, hidden global service graphs, and import-time runtime work. Every implemented dependency edge must state its purpose and contract. Validate actual source imports; a manually drawn diagram is not proof.

## Terminal and chart interaction boundaries

- `domain.market_data` owns normalized broker, account-currency, and instrument-specification values. It has no terminal or GUI imports.
- `application.ports.terminal_observation` defines read-only inspection of the local terminal and its instruments. It has no credential, login, order, or account-mutation methods.
- `adapters.metatrader` translates local terminal-reported metadata. It must not infer broker identity from symbol spelling or query external market-data services.
- `adapters.windows` owns window/control interaction, local screenshots, and bounded mouse/keyboard input. It is the only input owner.
- `application.ports.chart_interaction` exposes chart capture/navigation/drawing gestures only; it exposes no order execution.
- `domain.chart` owns price/time calibration and inverse transforms; the Windows adapter supplies viewport observations and pointer actions only.
- `domain.analysis` consumes timestamped observations and normalized bars; it does not inspect pixels, call the terminal, or control the mouse.
- `domain.drawing` owns drawing anchors and geometry; the Windows adapter executes gestures and captures post-action evidence.
- All operational market observations must originate from the connected local MetaTrader terminal or its visible chart. External quote APIs, web feeds, cloud vision, and remote broker directories are prohibited.
- A disconnected, ambiguous, stale, or uncalibrated terminal/chart state blocks the relevant use case.
