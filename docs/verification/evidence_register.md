# Evidence register

Record each verification item with a stable identifier, requirement reference, exact commit SHA, environment, command or procedure, result, artifact location, reviewer, and date. Statuses distinguish not assessed, passed, failed, blocked, and not applicable. Missing evidence is not a pass.

## Current Windows chart-capture candidate (PR #4; not merged)

- Exact source commit tested: `67143d93e4114a5230f22c43e55b5a8e6c242263` on `upgrade/windows-chart-capture-mainline`.
- Pull request [#4](https://github.com/Mohammad8917/MetaTrader-53/pull/4) remains open and unmerged. The main branch remains at `7b0b51a48e8ff3679e17dffe80da89b80e9808d4`; no candidate code has been integrated into main.
- Windows CI run [52302075330](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075330) succeeded on the exact source commit; all four jobs passed: Windows CPython 3.13, 3.14, 3.15, and security/build validation.
- Exact interpreters: CPython 3.13.17, 3.14.11, and 3.15.3 on Windows.
- Each Python matrix leg passed Ruff format/lint, strict mypy, import-linter, and all 259 tests. Each leg reported 878 executable statements and 344 branches, zero misses, 100.00% statement and branch coverage.
- Security/build validation passed: pip-audit reported no known vulnerabilities, Bandit reported no issues, and distribution build succeeded.
- CodeQL run [52302075271](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075271) succeeded on the exact same source commit.
- The adapter now fails closed on multiple visible chart identities; it connects only to an already-running terminal and does not launch, maximize, restore, or focus it. It requires Per-Monitor V2 DPI awareness and a Workspace rectangle contained in one physical monitor.
- Capture identity and Workspace geometry are revalidated after MSS capture. PNG validation checks IHDR, chunk ordering/CRC, contiguous IDAT, IEND, OpenCV decode, decoded dimensions, and three-channel shape. A test exercises the actual pinned `mss.tools.to_png` output. NumPy is directly pinned because the adapter uses `numpy.frombuffer` as the in-memory OpenCV buffer bridge.
- A process-local non-blocking lock serializes capture transactions across adapter instances; concurrent calls fail closed. Main-window visibility/minimized state is rechecked immediately before and after MSS, and `captured_at` is recorded immediately after MSS returns.
- A conservative Win32 Z-order probe checks topmost and non-topmost bands, visible windows, DWM cloaking and extended-frame bounds (with `GetWindowRect` fallback). UIA child Window/Dialog/Menu/ToolTip overlays overlapping the Workspace are rejected before and after capture. These checks use bounding rectangles and do not prove pixel-perfect absence of every transient or transparent overlay.
- The port now carries `ChartCapture.capture_scope="workspace"`. Its `viewport` describes the captured Workspace rectangle, not the plot-area rectangle. The current UIA chart selector still relies on title parsing; no stable AutomationId/ClassName selector has been verified against a live MT5 UI tree. Plot-area detection, OCR/axis reading, chart calibration, hard cancellation of synchronous UIA/COM calls, and real MT5 acceptance remain outstanding.
- All Windows UIA, Win32 Z-order, and capture orchestration tests use controlled fakes. The MSS encoder fixture and OpenCV decoder run for real, but no real MT5 screenshot or live interaction acceptance has been performed.
- One non-failing upstream `SyntaxWarning` remains in `pywinauto.keyboard.py` for invalid escape sequence `\\;`; it is not suppressed.

## Previously verified source and causal fractal pivot detector

- Exact tested source commit: `f991c790737b343b944a9de033dd9c2f4339350f`.
- Windows CI run [52118006209](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52118006209): success on the exact commit; all four jobs passed (Windows CPython 3.13, 3.14, 3.15, and security/build validation).
- Exact interpreters: CPython 3.13.17, 3.14.11, and 3.15.3 on Windows.
- Each Python matrix leg passed Ruff format/lint, strict mypy, import-linter, and all 112 tests.
- Each Python matrix leg reported 362 executable statements and 150 branches, zero missed, 100.00% statement and branch coverage.
- Security/build validation passed: pip-audit reported no known vulnerabilities, Bandit reported no issues, and distribution build succeeded.
- One non-failing upstream `SyntaxWarning` remains in `pywinauto.keyboard.py` for invalid escape sequence `\\;`; it is not suppressed.
- The current `ConfirmedPivotDetector` is adapted from ta4j's `FractalDetectionHelper` and recent fractal swing indicators at upstream commit `f56c651c2c369ca920c844e51321bd7990009ac9`. It supports asymmetric preceding/following windows, bounded equal-price plateaus with deterministic midpoint selection, Decimal OHLC, timezone-aware timestamps, closed bars only, bounded streaming state, and separate pivot/confirmation indices and timestamps.
- The ta4j source files declare SPDX MIT; the upstream `pom.xml` and README also declare MIT. GitHub repository metadata reports `NOASSERTION` and the inspected tree has no root `LICENSE` file. This inconsistency is explicitly documented. The source-level SPDX declaration is the basis for this limited adaptation; attribution and MIT text are included in `licenses/MIT-ta4j.txt` and `docs/development/third_party_notices.md`.
- Earlier QuantConnect Lean symmetric-pivot adaptation is no longer in the current source tree. Its attribution and Apache-2.0 license remain recorded because that historical revision is reachable in Git history.
- CodeQL run [52118006238](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52118006238): success on the exact source commit `f991c790737b343b944a9de033dd9c2f4339350f`. The later `0bf43a3` commit changes only research/evidence documentation; the source tree is unchanged.
- The detector is one causal analysis primitive only. It does not establish a complete market-structure engine, trend/range regime classification, BOS/CHoCH, support/resistance scoring, multi-timeframe confluence, entry/stop/target analysis, or trading performance.

## Previous verified foundation and mapping baseline

- Tested source commit: `a048941f774ee479554d3b94760f9cf1e8fd8c2c`.
- Windows CI run: [52109868137](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52109868137); conclusion: success.
- The CI run completed all four jobs successfully: Windows CPython 3.13, 3.14, 3.15, and security/build validation.
- Exact interpreters: CPython 3.13.17, 3.14.11, and 3.15.3 on Windows.
- Each Python matrix leg passed lock consistency, locked installation, Ruff format/lint, strict mypy, import-linter, and all 81 tests.
- Branch and statement coverage was 100.00% on every matrix leg for the code present at this commit: 218 executable statements and 84 branches; zero missed statements and branches.
- Security/build job passed: pip-audit reported no known vulnerabilities, Bandit reported no issues, and distribution build succeeded.
- The matrix still emits one non-failing upstream `SyntaxWarning` from `pywinauto.keyboard.py` for an invalid escape sequence (`\\;`). The warning is not suppressed and remains an upstream dependency follow-up.
- The 100% result applies only to the current foundation and metadata-mapping code. It does not imply that terminal integration, chart operation, OCR, drawing, market analysis, or replay code exists or is validated.

## Previous desktop dependency evidence

- Dependency-lock generation commit: `fd8861adcf7863bc6a0780378d2fa115f04fac64`; generated by uv 0.14.0 on Windows with CPython 3.15.3. The lock was generated by uv, not handwritten.
- Earlier source/configuration commit: `8ff24fe0d34e79fee27a93dabda36b54e7391e87`.
- Earlier CI run 35: `52106246282`; conclusion: success.
- The `desktop` extra installed and imported `pywinauto==0.6.9`, `mss==10.2.0`, and `opencv-python-headless==5.1.0.95` on all three supported Python versions.
- No third-party source is copied into `src/`; these projects are installed as pinned dependencies.

## Static security analysis

- CodeQL run [52108392981](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52108392981): success on commit `e86bbfbf1eb282d5b9cb8102b5cbdcf504541248`.
- CodeQL run [52108855780](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52108855780): success on commit `db3d163efe14903d4ea0ad8b74b083235c1a089e`.
- CodeQL run [52109285304](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52109285304): success on commit `c28a0383f687a55ec797288c6d62472c9036e5f8`.
- CodeQL run [52109060246](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52109060246): success on commit `7eccba4b5fdff5fa12b2f532573149d5fbb39799`.
- CodeQL run [52110209448](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52110209448): success on the current documentation-synchronized commit `c6e1862a94c1c6539f4e38a516ed3b73715a2ac6`.

## Prior user-run MT5 identification diagnostic (2026-12-27; limited evidence)

- The reported monitor was 1366×768 (Generic PnP Monitor, primary); DPI awareness was not reported.
- The Win32 tree showed a visible AfxFrameOrView140su window, HWND 788204, rectangle (28,143,892,461); a hidden Edit control, HWND 722588, appeared repeatedly at depths 1/2 with empty text and rectangle (80,167,175,187).
- The diagnostic saved a full-display PNG at 1366×768 and reported completion; it did not provide a verified MT5 chart title, UIA AutomationId/ClassName tree, Workspace pane rectangle, plot-area rectangle, or image-to-symbol/timeframe correspondence.
- No UI interaction was performed. This diagnostic is not evidence that the current chart selector is stable or that the screenshot belongs to the selected chart. The visible MFC class name alone must not be used as a replacement selector.

## Product verification boundary

- Terminal/broker/instrument domain models and a pure metadata mapper have deterministic unit tests. The mapper translates already-extracted mapping data; it does not call the MetaTrader5 package, inspect processes, or connect to a terminal.
- The domain preserves tri-state connection status. A disconnected or unknown state cannot claim broker identity, account currency, or an available instrument catalogue. A connected terminal may retain unknown broker identity.
- Instrument precision fields may remain unknown. Zero precision values are mapped to unknown; negative, non-finite, or malformed values are rejected. No dependent price calculation may proceed without the precision it requires.
- The mapper preserves exact symbol names and base/profit/margin currency distinctions. It never infers quote currency from profit currency or symbol text.
- The mapper filters account metadata to company/server/currency and does not copy login identifiers, passwords, or balances into the domain snapshot.
- The read-only terminal observation port and bounded chart-interaction port are defined. Port tests assert that neither exposes order/position/account mutation.
- No concrete adapter has yet been validated against a real running MetaTrader 5 terminal. The current Windows capture candidate has deterministic fake-based tests for process/window selection, chart identity, Z-order, UIA child overlays, and image validation, plus an actual MSS PNG-encoder fixture; actual terminal process discovery, broker/server extraction, account currency extraction, complete symbol enumeration, instrument specification extraction, and live screenshot correspondence remain unproven.
- No real MT5 screenshot, mouse/keyboard drawing sequence, or post-draw pixel/anchor acceptance test has been run. The selected GUI/image packages and deterministic adapter paths have been tested, but not against a real terminal build, theme, monitor, or DPI settings.
- No OCR engine has been selected or benchmarked against representative MT5 screenshots.
- The multi-timeframe and market-structure documents define required behavior. A causal confirmed-pivot primitive now exists, but the full analysis engine, swing sequencing, BOS/CHoCH, support/resistance scoring, multi-timeframe confluence, entry/stop/target algorithms, and historical replay are not yet implemented or validated.
- No external market-data API or cloud vision source is part of the selected architecture. Operational observations are restricted to the connected local terminal and its broker feed/visible chart.
- 100% branch coverage is now actively enforced for current code. It must remain enforced as product code is added; no coverage result may be generalized beyond the exact tested commit and source scope.

Do not mark any unrun real-terminal, chart-interaction, OCR, drawing, or analysis acceptance test as passed.

## Process-instance identity hardening (verified on current PR #4 head)

- Process-instance identity hardening was introduced in `e01fa1053df9b75a53f77a6951be4e290110b534`; the fully verified current candidate head is `67143d93e4114a5230f22c43e55b5a8e6c242263`. PR #4 remains open and unmerged.
- Terminal-window identity now contains the exact normalized executable path match, PID, HWND, and the 64-bit process creation FILETIME obtained with GetProcessTimes while the process handle is open.
- pywinauto connects by the selected PID, not by path-based process discovery. The adapter verifies the connected PID and main-window HWND, then re-enumerates the complete identity before and after screenshot capture.
- This rejects a process restart that reuses the same PID and HWND but has a different creation timestamp. Multiple matching MT5 main windows and process-inspection failures fail closed.
- Added deterministic tests for process-creation-time API failure, zero timestamps, preservation of high 64-bit timestamp bits, and PID/HWND reuse after a process restart. These are fake-based tests, not live Windows process acceptance.
- Current CI run [52302075330](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075330) and CodeQL run [52302075271](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075271) both succeeded on head `67143d93e4114a5230f22c43e55b5a8e6c242263`. All three Windows Python matrix legs passed 259 tests each with 100.00% statement and branch coverage (878 statements, 344 branches).
- No live MT5 screenshot correspondence, UIA selector stability, or production acceptance is established by this change.


## Pivot plateau boundary regression (verified on current PR #4 head)

- A confirmed boundary defect was found in `ConfirmedPivotDetector._find_confirmed_pivot`: when an equal-price plateau reached the beginning of the available window, the backward scan could continue through negative tuple indices and wrap to newer observations, eventually raising `IndexError` or comparing the wrong bars.
- The scan now stops at offset zero before reading a preceding element. A regression test uses a three-bar initial window, equal highs, and an allowance larger than the available history; it proves the detector rejects the unconfirmed candidate without wrapping or raising.
- The regression is included in exact head `67143d93e4114a5230f22c43e55b5a8e6c242263`; all 259 tests pass on CPython 3.13.17, 3.14.11, and 3.15.3 with 100.00% statement and branch coverage.
- This is deterministic domain-test evidence only; it does not prove trading-signal quality or live-market performance.
