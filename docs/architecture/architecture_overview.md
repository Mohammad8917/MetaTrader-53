# Architecture overview

Status: proposed project architecture; not architecture-ready and not evidence of implementation.

Use a small dependency-directed design:

1. `domain` owns authoritative domain concepts, invariants, and calculations.
2. `application` owns use-case orchestration and the ports required by those use cases.
3. `adapters` implement external boundaries, including MetaTrader, Windows, and persistence.
4. `presentation` owns desktop interaction and rendering, not domain decisions.
5. `bootstrap` is the composition root and owns construction and wiring.

Dependencies point inward. Domain code must not depend on GUI, operating-system, terminal, network, or persistence implementations. Windows is the required desktop platform. CPython support starts at 3.13 and follows the supported stable-series policy in the canonical Master Policy. This scaffold does not authorize product implementation. Add packages or abstractions only for verified requirements and explicit ownership.
