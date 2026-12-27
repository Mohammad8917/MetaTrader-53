# Local MetaTrader terminal, broker, and instrument discovery

## Purpose and source boundary

The application discovers the MetaTrader 5 terminal already installed and connected on the user's Windows desktop. It must not require the user to upload candles, account exports, screenshots, or broker lists. It must not call web quote providers, external broker directories, cloud vision, or remote market-data APIs. The visible terminal and its own connected broker feed are the only permitted operational source.

Terminal discovery and chart interaction are read-only. This requirement does not authorize login automation, credential collection, order placement, position changes, or account operations.

## Terminal and broker identity

- Identify the actual MetaTrader 5 process/window and verify its executable/product identity before reading any displayed information.
- Detect the terminal product/build and current connection state. Connection state is tri-state: connected, disconnected, or unknown; an unreadable state must not be coerced to disconnected or connected.
- When connected, capture the broker/company name and exact trade-server name from terminal-reported UI/account context. Do not infer the broker from the symbol name, logo alone, or a remembered broker list.
- Preserve company and server as separate values. A broker may expose multiple demo/live servers and multiple account types.
- If the terminal is disconnected or connection state is unknown, broker identity, account currency, and the available instrument catalogue must be unknown/unavailable. A connected terminal may still have an unknown broker identity; do not confuse identity uncertainty with connection failure.
- Do not persist account login numbers, passwords, investor passwords, authentication tokens, or terminal credential files. Account currency is permitted only when connection is verified; account identity is not required for this feature.
- Record observation time, terminal build, connection state, and provenance for every snapshot.

## Account and instrument currencies

These values are distinct and must never be conflated:

1. **Account currency** — the deposit/profit currency reported for the connected trading account.
2. **Base currency** — the first currency of a currency-pair instrument when the broker exposes it.
3. **Profit currency** — the currency in which instrument profit/loss is calculated.
4. **Margin currency** — the currency used for margin calculation.
5. **Quote currency** — the second currency of a currency pair, when the instrument is actually a currency pair.

The terminal may expose CFDs, metals, indices, futures, shares, crypto instruments, and broker-specific synthetic symbols. Do not force every instrument into a six-letter FX-pair model. Currency fields may be absent or broker-specific. Preserve the terminal's exact values and represent unknown fields as unknown.

## Official API mapping and non-inference rules

When the official MetaTrader5 Python API is used through an isolated adapter, its documented read operations include `terminal_info()`, `account_info()`, `symbols_get()`, and `symbol_info()`. The adapter must use only these approved read operations and must filter returned named tuples before they cross the adapter boundary.

- `account_info()` returns a broad account structure. Serialize only the explicitly required company, server, and currency fields; discard login/account identifiers, account holder name, balances, equity, margin, and all credentials.
- `terminal_info()` may provide terminal name, build, path, company, and connection status. The path must match the already-discovered running terminal; do not launch or attach to an unverified terminal.
- `symbols_get()` can enumerate the terminal's symbol catalogue. Preserve exact names and inspect each returned specification without changing Market Watch selection.
- The documented symbol fields include base, profit, and margin currencies. They do not provide a separate universally authoritative `quote_currency` field. Do not copy `currency_profit` into `quote_currency` or infer a pair from a six-character name; leave quote currency unknown unless a separately validated instrument classification supplies it.
- Do not infer trading-session schedules from session activity counters. If the selected API does not expose a required session schedule, record it as unavailable and block calculations that depend on broker session boundaries.

## Symbol discovery and broker-specific naming

- Enumerate the symbols available in the connected terminal/Market Watch and inspect each exact instrument specification when required.
- Preserve prefixes, suffixes, punctuation, case, and broker grouping/path (for example, do not silently map `EURUSD.a` to `EURUSD`).
- Fuzzy alias resolution may show candidates, but must never silently select a candidate. The user-visible instrument identity must match the exact terminal symbol.
- Capture description, base/profit/margin currencies, digits, point, tick size, contract size, and relevant trading-session metadata when the terminal exposes them.
- Keep account currency separate from each instrument's currency fields.
- Detect stale, incomplete, duplicate, inconsistent, or unavailable specifications. Never invent missing currency codes or precision.

## Freshness and failure handling

A terminal snapshot is time-stamped and tied to the exact terminal window, broker server, and symbol. Re-check connection and symbol identity after terminal/account switching, symbol changes, or reconnection. A disconnected terminal, unknown connection state, stale quote, unavailable history, ambiguous symbol, or missing specification must produce an explicit blocked/unknown state rather than a guessed value.

## Acceptance

- A controlled Windows test terminal can be discovered without user-supplied data.
- The broker company and server are distinguished and traced to visible terminal evidence.
- Account currency is not confused with base/profit/margin/quote currency.
- Broker-specific symbol suffixes and prefixes survive round-trip unchanged.
- Non-FX instruments with missing base/quote currencies are represented correctly.
- Disconnected, unknown, and ambiguous states fail closed.
- Tests prove no credential/login/password fields are part of the domain snapshot or observation port.
- The observation interface exposes no trading or account-mutation operation.
