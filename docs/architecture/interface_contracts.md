# Interface contracts

Every maintained boundary contract must define applicable input/output schemas, units, encoding, identity, validation, invariants, error taxonomy, retryability, side effects, state transitions, timeout, cancellation, idempotency, execution affinity, versioning, security, preconditions, and postconditions.

Use the simplest mechanism matching the contract: typed function signatures for simple calls, data models for structured data, and behavioral protocols only where substitutability is required. Do not add generic interfaces by habit.
