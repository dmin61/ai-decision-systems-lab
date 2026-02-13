AI Decision Systems Lab
Purpose

A controlled research environment for designing and evaluating reliable AI-assisted decision systems.

This lab focuses on:

Deterministic decision modeling

Explicit policy definition

Formal invariants

Sensitivity and fragility analysis

Evaluation-first engineering

Architecture (v1)
Core Engine

experiments/weighted_decision_v1/decision_engine.py

Implements:

Weighted aggregation

Explicit weight constraints (0 ≤ weight ≤ 1)

Total-weight > 0 requirement

Deterministic ranking

Sensitivity Layer

sensitivity.py

Implements:

One-at-a-time weight perturbation

Renormalization

Fragility metrics:

flip_count

flip_rate

drivers

Evaluation Artifacts

evaluation/metrics_definition_v1.md

Documents:

Metric definitions

Interpretations

Limitations

Reliability Guarantees (v1)

Hard failure on undefined configurations

Invariance under criteria reordering

Robustness to zero-weight criteria

Deterministic behavior under identical inputs

Explicit fragility quantification

Design Principles

Policy before implementation

Tests define behavior

No silent fallbacks

Deterministic core before AI layers

Evaluation artifacts are first-class citizens

Not Yet Included

Probabilistic weight uncertainty

Joint perturbations

Monte Carlo simulation

LLM-driven criteria generation

Explanation layer

Status

Current: v1 deterministic engine + fragility metrics
Tests: 21 passing
Next: extended fragility modeling