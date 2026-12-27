# Drawing and interaction requirements

The drawing domain owns geometric primitives, stable anchors, constraints, and geometry invariants. Desktop presentation owns pointer/keyboard interaction and rendering. The persistence adapter owns storage I/O.

Required capabilities include creating, selecting, moving, editing, and saving drawings. Anchors remain attached to intended time/price coordinates across viewport and scale changes. After drawing or editing, rendered geometry is checked against intended anchors and tolerances.

Tool selection accounts for detected market regime and analytical task. The system declines to draw or recommend a tool when prerequisites or evidence are insufficient. Visual verification proves rendering alignment only, not market interpretation.
