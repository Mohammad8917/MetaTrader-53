from metatrader.application.ports.chart_interaction import ChartInteractionPort
from metatrader.application.ports.terminal_observation import TerminalObservationPort


def _public_protocol_methods(protocol: type[object]) -> set[str]:
    return {
        name
        for name, value in vars(protocol).items()
        if callable(value) and not name.startswith("_")
    }


def test_terminal_observation_port_exposes_only_read_operations() -> None:
    assert _public_protocol_methods(TerminalObservationPort) == {
        "capture_snapshot",
        "inspect_instrument",
    }


def test_chart_interaction_port_exposes_only_bounded_chart_operations() -> None:
    assert _public_protocol_methods(ChartInteractionPort) == {
        "capture_chart",
        "focus_chart",
        "select_symbol",
        "select_timeframe",
        "activate_drawing_tool",
        "click",
        "drag",
        "cancel_current_action",
    }
