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
| `numpy` | 2.5.5 | BSD-3-Clause plus vendored component notices | Byte-buffer array passed to OpenCV image decoding |
| `opencv-python-headless` | 5.1.0.95 | Apache-2.0; bundled third-party notices apply | Local chart-image processing without a second GUI stack |

The OpenCV wheel contains third-party components, including FFmpeg under LGPLv2.1; the package's `LICENSE-3RD-PARTY.txt` and wheel metadata remain authoritative. The NumPy wheel metadata records BSD-3-Clause, 0BSD, MIT, Zlib, and CC0-1.0 license material; Windows wheels also bundle OpenBLAS (BSD-3-Clause) and libgfortran (GPL-3.0-with-GCC-exception-3.1). Preserve complete installed-wheel license notices during distribution. NumPy is used only as the byte-buffer bridge for OpenCV decoding, not for market calculations. The pywinauto BSD-3-Clause and MSS MIT license texts are supplied by their installed distributions.

The optional dependency set must pass Windows CI installation/import checks on CPython 3.13, 3.14, and 3.15. A successful import does not prove correct interaction with every broker terminal theme, display scaling mode, or MT5 build. The application-specific UI acceptance suite remains required.

## Current adapted analytical algorithm

The causal fractal-pivot confirmation in `src/metatrader/domain/analysis/pivots.py` is adapted from the detection semantics in:

- [ta4j FractalDetectionHelper.java](https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009ac9/ta4j-core/src/main/java/org/ta4j/core/indicators/FractalDetectionHelper.java)
- [ta4j RecentFractalSwingHighIndicator.java](https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009/ta4j-core/src/main/java/org/ta4j/core/indicators/RecentFractalSwingHighIndicator.java)
- [ta4j FractalDetectionHelperTest.java](https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009/ta4j-core/src/test/java/org/ta4j/core/indicators/FractalDetectionHelperTest.java)
- [ta4j RecentFractalSwingHighIndicatorTest.java](https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009/ta4j-core/src/test/java/org/ta4j/core/indicators/RecentFractalSwingHighIndicatorTest.java)

Reviewed upstream commit: `f56c651c2c369ca920c844e51321bd7990009ac9`.

The inspected upstream source files declare `SPDX-License-Identifier: MIT`; the upstream `pom.xml` states that all source code is under MIT, and its README displays an MIT license badge. The GitHub repository API reports `NOASSERTION` and the inspected tree has no root `LICENSE` file. This repository-level metadata inconsistency is explicitly recorded rather than hidden. The file-level SPDX declaration is the basis for this limited adaptation. The upstream `AUTHORS` file is retained as the attribution reference; the applicable MIT text is included at `licenses/MIT-ta4j.txt`.

This is an adaptation, not a verbatim Java port. The Python implementation adds Decimal prices, immutable validated OHLC bars, timezone-aware close timestamps, independent preceding/following windows, bounded streaming state, a deterministic midpoint for permitted equal-price plateaus, explicit pivot and confirmation indices/timestamps, and rejection of provisional bars. It emits only after all required right-side completed bars have arrived. The larger upstream Elliott-wave detector, concurrency/cache framework, and strategy code are not copied.

## Historical analytical adaptation (superseded)

An earlier revision of `src/metatrader/domain/analysis/pivots.py` adapted the symmetric pivot-window comparison from QuantConnect Lean's `Indicators/PivotPointsHighLow.cs`, reviewed at commit `b8e3449b351389bdec58cd12b4c8995c02cef98e`.

Copyright 2014 QuantConnect Corporation. The source was licensed under Apache-2.0; the complete license text remains at `licenses/Apache-2.0.txt`. That implementation has been superseded and is no longer present in the current source tree. Its attribution and license remain recorded because the historical revision is still reachable in Git history. The current pivot implementation is the ta4j-derived adaptation above.
