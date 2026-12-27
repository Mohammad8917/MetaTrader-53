# Module ownership register

The Project Owner is accountable for this initial register. Implementation-level delegation must be recorded before a package becomes architecture-ready.

| Package | Sole responsibility | Must not own |
|---|---|---|
| `metatrader.domain.market_data` | Normalized market data, broker identity, account currency, and instrument specifications | Terminal I/O, persistence |
| `metatrader.domain.chart` | Chart axes, coordinate semantics, scales, transforms | GUI rendering, data acquisition |
| `metatrader.domain.analysis` | Analysis concepts, regime classification, evidence, conclusions | UI decisions, terminal access |
| `metatrader.domain.drawing` | Drawing geometry, anchors, geometric invariants | Screen widgets, persistence I/O |
| `metatrader.application` | Use-case orchestration | Authoritative domain rules, framework APIs |
| `metatrader.application.ports` | Read-only terminal observation and bounded chart-interaction contracts | Concrete integrations |
| `metatrader.adapters.metatrader` | Local terminal discovery and metadata translation | Analysis, chart UI control, trade execution |
| `metatrader.adapters.windows` | Windows window discovery, screenshot capture, and mouse/keyboard input | Product policy, market analysis, chart geometry rules |
| `metatrader.adapters.persistence` | Persistence implementation and mapping | Authoritative domain decisions |
| `metatrader.presentation.desktop` | Desktop UI, interaction, rendering | Analysis, geometry, trading decisions |
| `metatrader.bootstrap` | Composition root and lifecycle wiring | Hidden global service graphs |

Split a package only when evidence shows its cohesive responsibility cannot remain independently testable. Do not create parallel owners for storage, connectors, security, logging, or observability without a verified requirement and overlap review.
