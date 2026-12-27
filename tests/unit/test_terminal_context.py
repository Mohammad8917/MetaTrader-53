from dataclasses import fields
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from metatrader.domain.market_data.terminal_context import (
    BrokerIdentity,
    InstrumentDescriptor,
    TerminalContext,
    TerminalSnapshot,
)


def _context(*, connected: bool = True) -> TerminalContext:
    broker = (
        BrokerIdentity(company=" Example Broker ", server=" Demo-Server ") if connected else None
    )
    return TerminalContext(
        product="MetaTrader 5",
        version="5000",
        broker=broker,
        account_currency=" eur ",
        connected=connected,
        observed_at=datetime(2026, 12, 27, tzinfo=UTC),
    )


def _instrument(symbol: str = "EURUSD.a") -> InstrumentDescriptor:
    return InstrumentDescriptor(
        symbol=symbol,
        description="Euro vs US Dollar",
        base_currency="eur",
        quote_currency="usd",
        profit_currency="usd",
        margin_currency="eur",
        digits=5,
        point=Decimal("0.00001"),
        tick_size=Decimal("0.00001"),
        contract_size=Decimal("100000"),
        path="Forex\\Majors",
    )


def test_broker_identity_trims_but_does_not_infer_values() -> None:
    broker = BrokerIdentity(company=" Broker Ltd ", server="Broker-Live-2")
    assert broker.company == "Broker Ltd"
    assert broker.server == "Broker-Live-2"


def test_terminal_context_normalizes_account_currency() -> None:
    assert _context().account_currency == "EUR"


def test_connected_terminal_requires_explicit_broker_identity() -> None:
    with pytest.raises(ValueError, match="must identify its broker"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency=None,
            connected=True,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_terminal_context_rejects_naive_observation_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency=None,
            connected=False,
            observed_at=datetime(2026, 12, 27),
        )


def test_instrument_preserves_exact_broker_symbol_and_normalizes_currencies() -> None:
    instrument = _instrument()
    assert instrument.symbol == "EURUSD.a"
    assert instrument.base_currency == "EUR"
    assert instrument.quote_currency == "USD"
    assert instrument.profit_currency == "USD"
    assert instrument.margin_currency == "EUR"


def test_non_fx_instrument_can_have_no_currency_pair_metadata() -> None:
    instrument = InstrumentDescriptor(
        symbol="US500.cash",
        description="US 500 cash index",
        base_currency=None,
        quote_currency=None,
        profit_currency="USD",
        margin_currency="USD",
        digits=1,
        point=Decimal("0.1"),
        tick_size=Decimal("0.1"),
        contract_size=Decimal("1"),
    )
    assert instrument.base_currency is None


def test_instrument_rejects_non_positive_tick_size() -> None:
    with pytest.raises(ValueError, match="tick_size"):
        InstrumentDescriptor(
            symbol="EURUSD",
            description="",
            base_currency="EUR",
            quote_currency="USD",
            profit_currency="USD",
            margin_currency="USD",
            digits=5,
            point=Decimal("0.00001"),
            tick_size=Decimal("0"),
            contract_size=Decimal("100000"),
        )


def test_snapshot_rejects_duplicate_symbols_case_insensitively() -> None:
    with pytest.raises(ValueError, match="unique"):
        TerminalSnapshot(
            context=_context(),
            instruments=(_instrument("EURUSD"), _instrument("eurusd")),
        )


def test_disconnected_terminal_cannot_claim_available_instruments() -> None:
    with pytest.raises(ValueError, match="disconnected terminal"):
        TerminalSnapshot(context=_context(connected=False), instruments=(_instrument(),))


def test_currency_fields_reject_ambiguous_non_codes() -> None:
    with pytest.raises(ValueError, match="account_currency"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency="EURO/USD",
            connected=False,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_terminal_context_does_not_store_account_credentials() -> None:
    field_names = {item.name for item in fields(TerminalContext)}
    assert field_names.isdisjoint(
        {"login", "account_id", "password", "investor_password", "authentication_token"}
    )
