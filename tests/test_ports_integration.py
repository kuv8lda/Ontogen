"""Integration smoke test for Hexagonal Ports (Phase 1).

Ensures MockBrainAdapter + PromptBuilder + ResponseCleaner interplay without touching heavy backends.
"""
from __future__ import annotations
from src.core.brain_adapters import MockBrainAdapter
from src.core.prompt_builder import PromptBuilder
from src.core.response_cleaner import ResponseCleaner


def test_mock_integration_cycle():
    brain = MockBrainAdapter(responses=["Привет."], surprise_sequence=[1.5])
    pb = PromptBuilder()
    rc = ResponseCleaner()

    observation = "Ты видишь стол и яблоко."
    mem = "Онтоген видел яблоко ранее."
    prompt = pb.build(observation, mem, step_id="t1")
    raw = brain.think(observation, memory_context=mem, internal_state={"curiosity":0.5})

    # In real flow raw would include prompt prefix when using full model; mock returns direct response
    cleaned = rc.clean(raw, prompt)

    assert cleaned.startswith("Привет")
    assert brain.last_surprise == 1.5
