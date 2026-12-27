from metatrader.application.ports.terminal_observation import TerminalObservationPort


def test_terminal_observation_port_exposes_only_read_operations() -> None:
    assert callable(TerminalObservationPort.capture_snapshot)
    assert callable(TerminalObservationPort.inspect_instrument)
    assert "capture_snapshot" in TerminalObservationPort.__dict__
    assert "inspect_instrument" in TerminalObservationPort.__dict__
