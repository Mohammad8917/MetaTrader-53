# Third-party notices

## Adapted infrastructure template

Portions of the generic infrastructure configuration are adapted from a publicly available MIT-licensed Python project template. No product code, product architecture, package names, repository identity, or application-specific dependencies were copied.

Copyright (c) 2026 Steve Morin

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Desktop runtime dependencies

No source code from these projects is vendored into this repository. They are consumed as pinned dependencies through the optional `desktop` extra.

| Package | Version | License | Sole responsibility |
|---|---:|---|---|
| `pywinauto` | 0.6.9 | BSD-3-Clause | Windows window/control discovery and mouse/keyboard input |
| `mss` | 10.2.0 | MIT | Local screen capture |
| `opencv-python-headless` | 5.1.0.95 | Apache-2.0; bundled third-party notices apply | Local chart-image processing without a second GUI stack |

The OpenCV wheel contains third-party components, including FFmpeg under LGPLv2.1; the package's `LICENSE-3RD-PARTY.txt` and wheel metadata remain authoritative. Distribution packaging must preserve dependency license notices. The pywinauto BSD-3-Clause and MSS MIT license texts are supplied by their installed distributions.

The optional dependency set must pass Windows CI installation/import checks on CPython 3.13, 3.14, and 3.15. A successful import does not prove correct interaction with every broker terminal theme, display scaling mode, or MT5 build. The application-specific UI acceptance suite remains required.

## Adapted analytical algorithm

The streaming symmetric-window pivot confirmation in `src/metatrader/domain/analysis/pivots.py` is adapted from the pivot-window comparison algorithm in QuantConnect Lean's `Indicators/PivotPointsHighLow.cs`, reviewed at commit `b8e3449b351389bdec58cd12b4c8995c02cef98e`.

Copyright 2014 QuantConnect Corporation.

The referenced source file is licensed under the Apache License, Version 2.0; the complete license text is included at `licenses/Apache-2.0.txt`. This adaptation is not a verbatim port: it uses immutable Python domain values, Decimal prices, timezone-aware timestamps, a bounded streaming window, explicit pivot and confirmation indices, and strict monotonic-time validation. A pivot is emitted only after the configured right-side bars arrive. No trading execution, broker connectivity, or strategy code is included.
