# Dependency boundaries

Allowed direction: `domain` has no dependency on outer layers; `application` may depend on domain and its own ports; `adapters` implement owned contracts and isolate external APIs; `presentation` calls application contracts but does not implement domain policy; `bootstrap` imports concrete components to wire the application.

Prohibit static import cycles, domain-to-GUI/Windows/terminal/persistence dependencies, duplicated authoritative logic or state, hidden global service graphs, and import-time runtime work. Every implemented dependency edge must state its purpose and contract. Validate actual source imports; a manually drawn diagram is not proof.
