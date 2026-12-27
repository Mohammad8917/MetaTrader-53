# ADR-001: Windows Desktop Application Foundation

**Status:** Proposed — framework selected for a controlled proof of concept; production adoption is not yet accepted  
**Decision owner:** Repository/Project Owner  
**Decision scope:** Desktop application presentation framework only  
**Target platform:** Windows x64  
**Python policy:** The repository Master Policy is authoritative; this ADR does not redefine or narrow its CPython support matrix  
**Review trigger:** Completion of the acceptance evidence in the Validation Plan, a material Qt/PySide support or licensing change, or a change to the product's deployment constraints

## 1. Context

The repository requires a Windows desktop application implemented under the repository's Python engineering policy. The application must keep product/domain behavior independent from presentation and infrastructure details. Its charting and analysis capabilities require independently testable numerical, temporal, geometric and interaction contracts; a general-purpose GUI or plotting package must not become the owner of those domain rules.

The current repository contains engineering standards but no implemented application, runtime dependency graph, packaging pipeline, or measured desktop prototype. Therefore, a framework can be selected as the preferred architectural foundation, but production readiness cannot be inferred from vendor documentation or another project's implementation.

The applicable policy constraints include:
- CPython support beginning at 3.13 and covering every stable feature series required by the Master Policy while it remains supported upstream.
- Windows as the required deployment platform.
- Explicit module ownership, dependency direction, narrow contracts, runtime boundary validation and deterministic resource lifecycles.
- Reproducible dependency management, strict static typing, automated quality gates and risk-proportionate tests.
- No speculative frameworks, duplicate authoritative logic or unnecessary abstraction layers.

## 2. Decision

Select **PySide6 (Qt for Python) as the preferred Windows desktop presentation framework**, subject to the proof-of-concept gates in §7.

This decision selects the application GUI foundation only. It does not select or approve:
- a trading engine, broker integration, strategy engine or market-data provider;
- a charting/plotting library or a chart-rendering implementation;
- a persistence technology, IPC mechanism, networking stack or plugin framework;
- a packaging toolchain or installer format;
- a Qt Widgets versus Qt Quick/QML application-wide UI strategy.

Those choices remain separate decisions and must be justified by concrete requirements and measured evidence. No external repository's directory structure, APIs, configuration, dependency set, naming, business rules or implementation is adopted by this ADR.

## 3. Architectural boundaries

The application architecture MUST preserve these ownership boundaries:

1. **Domain and analysis:** Owns product concepts, analysis rules, market-state interpretation, numerical semantics and domain contracts. It MUST NOT depend on PySide6 or other presentation APIs.
2. **Application orchestration:** Owns use-case coordination, lifecycle orchestration and application-level workflows. It MUST depend on domain contracts rather than concrete GUI widgets.
3. **Presentation:** PySide6 is confined to the Windows desktop presentation boundary. It owns windows, widgets/views, user input translation and presentation state only. It MUST NOT become the canonical owner of market calculations, trading rules, chart geometry or persisted domain state.
4. **Adapters and infrastructure:** Own external I/O, terminal/broker communication, persistence, process boundaries and other infrastructure integrations behind explicit contracts.
5. **Chart subsystem:** Its domain-facing coordinate, time, price, scale, anchor, drawing and interaction contracts MUST remain independent of the selected GUI toolkit. A rendering adapter may use Qt APIs, but the canonical semantics and validation MUST remain outside that adapter.

The dependency direction MUST point from presentation and infrastructure adapters toward stable application/domain contracts. Domain logic MUST NOT import GUI modules. Cross-boundary data MUST be validated at the receiving boundary.

This ADR introduces no additional generic layer by itself. A boundary is to be implemented only where an identified dependency, lifecycle, testability or isolation requirement needs it.

## 4. Options considered

### 4.1 PySide6

Selected as the preferred presentation framework because it is the official Python binding for Qt, documents Windows support, provides a broad desktop application toolkit, and has current package metadata identifying CPython 3.13, 3.14 and 3.15 compatibility. Its licensing model requires an explicit distribution and compliance review before release.

### 4.2 PyQt6

Not selected as the default. It remains a technically possible alternative, but no demonstrated project-specific advantage currently outweighs the benefit of standardizing on the official Qt for Python binding. It must not be added alongside PySide6 without a separately approved need.

### 4.3 Dear PyGui and Flet

Not selected. The current evidence does not establish a stronger fit for the required desktop application boundaries, the full rolling CPython support policy, and the precise chart interaction contracts. They may be reconsidered only if a measured prototype demonstrates a material advantage.

### 4.4 Trading platforms and engines

External trading systems and engines are not presentation-framework alternatives. Their architecture may inform independent engineering evaluation, but their product structure, runtime assumptions, APIs, modules and configuration are not adopted.

### 4.5 Chart rendering

No chart renderer is selected in this ADR. General chart APIs do not, by themselves, prove correctness for financial time/price transforms, drawing anchors, editable annotations or post-render verification. Qt Charts is not selected for new development because Qt documents it as deprecated since Qt 6.10. Qt Graphs and a dedicated renderer may be evaluated separately, but neither is approved here.

## 5. Consequences

### Positive

- Establishes one primary desktop GUI binding and avoids parallel GUI frameworks.
- Provides a clear presentation boundary that can be tested independently from domain and numerical logic.
- Allows the application to use Qt desktop capabilities without making Qt types part of domain contracts.
- Keeps chart-engine selection open until the specialized requirements are demonstrated.

### Negative and residual risks

- Qt/PySide binary wheels, native plugins and deployment behavior must be validated on clean Windows environments.
- Static typing across Python/C++ bindings may require carefully scoped typed boundaries; global type-checker weakening is not acceptable.
- Qt licensing obligations depend on the exact modules, distribution model and use of the LGPL/GPL or commercial terms. Legal compliance is a release prerequisite, not assumed by this decision.
- Vendor support for a particular Python version does not prove that the entire application's transitive dependency set supports that version.
- Framework adoption can create GUI-thread, event-loop, resource-lifecycle and shutdown risks; these require explicit design and tests.
- This framework decision does not solve chart performance or geometric correctness.

## 6. Security and reliability implications

- Treat all GUI-originated values, imported files, clipboard content, drag-and-drop data and external responses as untrusted input.
- Keep secrets and account credentials outside presentation state, logs, screenshots and crash output.
- Do not execute user-controlled commands or dynamically load untrusted code through GUI actions.
- Define GUI-thread affinity, worker ownership, cancellation, timeout, shutdown and resource cleanup before introducing concurrency.
- Keep long-running analysis and I/O operations off the GUI event loop; communicate results through explicit, typed messages or application contracts.
- Ensure UI failure cannot silently mutate authoritative domain state or bypass validation.
- Validate the exact dependency and license inventory for every release candidate.

## 7. Validation plan and acceptance gates

The framework remains **proposed** until all applicable gates pass on the exact reviewed commit.

### 7.1 Runtime and dependency compatibility

- Build and install clean environments for every currently required stable CPython series, including 3.13, 3.14 and 3.15.
- Verify every direct and transitive runtime, test, typing and build dependency against the same matrix.
- Verify the repository's rolling latest-stable adoption process for future CPython releases; do not infer future compatibility from today's package classifiers.
- Record exact interpreter builds, dependency lock state, wheel availability, platform architecture and test results.

### 7.2 Windows execution and packaging

- Run on clean supported Windows x64 environments without relying on undeclared developer-machine software.
- Verify startup, normal shutdown, abnormal termination, upgrade, uninstall and recovery behavior.
- Produce reproducible release artifacts from the locked environment.
- Inspect bundled native libraries, plugins, licenses and provenance.
- Validate installation and launch under a least-privilege user account.

### 7.3 Architecture and quality

- Verify that domain and application modules import no PySide6 modules.
- Verify dependency direction and absence of forbidden import cycles.
- Run the canonical Ruff, strict Mypy, test, security and build gates from the repository standards.
- Verify explicit ownership, public contracts, error handling, cancellation and deterministic resource cleanup.
- Test GUI-thread safety and ensure long-running work does not block the event loop.

### 7.4 Product-specific chart integration

A separate chart-engine decision and proof of concept MUST verify, at minimum:
- explicit, independently testable support and resistance analysis: candidate levels and trendlines must retain their source observations, pivot/interaction evidence, price tolerance, temporal scope, invalidation/breakout state and deterministic ranking inputs;
- strong/weak support and resistance classifications MUST be evidence-derived and explainable. A score MUST expose its contributing factors and uncertainty; touch counts or clustering alone MUST NOT be treated as proof of strength;
- entry, stop-loss and take-profit outputs MUST be represented as distinct analytical proposals with explicit rationale, invalidation conditions, price/time anchors and risk/reward assumptions. They MUST NOT trigger orders or imply execution authority;
- analysis MUST be able to return an explicit insufficient-evidence / no-signal outcome rather than force a level, trendline, entry or risk target;
- distinguish analytical detection from chart presentation: drawing an entry/SL/TP overlay or displaying an existing position does not prove that the underlying analytical levels were correctly derived;
- exact time and price coordinate transformations and inverse transformations;
- decimal price representation and valid positive-domain behavior for logarithmic scaling;
- elapsed-time and bar-slot semantics without conflating them;
- stable anchor identity through zoom, pan, resize, data updates and timeframe changes;
- drawing creation, selection, movement, editing, deletion and persistence contracts;
- regime-aware tool selection and abstention when evidence is insufficient;
- post-render geometric verification against the intended data-space anchors;
- performance and correctness under representative large and streaming datasets.

A visually plausible chart is not acceptance evidence for numerical or geometric correctness.

### 7.5 Decision outcome

The proof-of-concept report MUST classify each gate as **passed**, **failed**, or **unverified**, attach reproducible evidence, list residual risks, and identify the exact tested commit and dependency lock. Any failed or unverified mandatory gate prevents production adoption. A later accepted ADR revision is required to change the selected framework or materially change its scope.

## 8. Evidence reviewed

The decision is based on independent assessment of the repository's own policies and the following primary technical references. These references establish framework facts only; they do not transfer another project's specifications or implementation.

- Qt for Python official documentation: https://doc.qt.io/qtforpython-6/
- PySide6 package metadata and supported Python classifiers: https://pypi.org/project/PySide6/
- Qt for Python deployment documentation: https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html
- Qt documentation on the deprecation of Qt Charts and the recommendation for Qt Graphs in new projects: https://doc.qt.io/qt-6/whatsnew610.html

Evidence review date: 2026-12-27.

## 9. Source independence

This ADR is an original decision record for this repository. It does not copy, import or adopt any external project's product requirements, directory tree, module names, APIs, settings, dependency pins, workflows, architecture diagrams, acceptance criteria or implementation. The only external facts retained are factual references about the selected framework and its documented support/licensing/deployment characteristics. All architectural boundaries and acceptance gates above are derived from this repository's own stated constraints and requirements.
