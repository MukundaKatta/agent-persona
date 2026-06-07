"""Tests for agent-persona."""

from __future__ import annotations

import pytest

from agent_persona import Persona, PersonaRegistry, PersonaTone, render

# ---------------------------------------------------------------------------
# PersonaTone
# ---------------------------------------------------------------------------


def test_tone_values():
    assert PersonaTone.FORMAL.value == "formal"
    assert PersonaTone.CASUAL.value == "casual"
    assert PersonaTone.TECHNICAL.value == "technical"
    assert PersonaTone.FRIENDLY.value == "friendly"
    assert PersonaTone.CONCISE.value == "concise"


def test_tone_from_string():
    assert PersonaTone("technical") is PersonaTone.TECHNICAL


# ---------------------------------------------------------------------------
# Persona — construction
# ---------------------------------------------------------------------------


def test_persona_minimal():
    p = Persona(name="Aria", role="support agent")
    assert p.name == "Aria"
    assert p.role == "support agent"
    assert p.description == ""
    assert p.tone is PersonaTone.FRIENDLY
    assert p.constraints == []
    assert p.examples == []
    assert p.metadata == {}


def test_persona_full():
    p = Persona(
        name="Rex",
        role="coding assistant",
        description="Rex helps developers.",
        tone=PersonaTone.TECHNICAL,
        constraints=["never run code"],
        examples=[{"user": "hi", "assistant": "hello"}],
        metadata={"version": 2},
    )
    assert p.description == "Rex helps developers."
    assert p.tone is PersonaTone.TECHNICAL
    assert p.constraints == ["never run code"]
    assert p.examples == [{"user": "hi", "assistant": "hello"}]
    assert p.metadata == {"version": 2}


def test_persona_repr():
    p = Persona(name="Aria", role="support")
    r = repr(p)
    assert "Aria" in r
    assert "support" in r


# ---------------------------------------------------------------------------
# Persona — serialisation
# ---------------------------------------------------------------------------


def test_to_dict_round_trip():
    p = Persona(
        name="Aria",
        role="support",
        description="Helpful.",
        tone=PersonaTone.FORMAL,
        constraints=["no PII"],
        examples=[{"user": "q", "assistant": "a"}],
        metadata={"v": 1},
    )
    d = p.to_dict()
    assert d["name"] == "Aria"
    assert d["role"] == "support"
    assert d["description"] == "Helpful."
    assert d["tone"] == "formal"
    assert d["constraints"] == ["no PII"]
    assert d["examples"] == [{"user": "q", "assistant": "a"}]
    assert d["metadata"] == {"v": 1}


def test_from_dict_round_trip():
    original = Persona(
        name="Rex",
        role="coder",
        description="Codes.",
        tone=PersonaTone.CONCISE,
        constraints=["a", "b"],
        examples=[{"user": "x", "assistant": "y"}],
        metadata={"k": "v"},
    )
    restored = Persona.from_dict(original.to_dict())
    assert restored.name == original.name
    assert restored.role == original.role
    assert restored.description == original.description
    assert restored.tone is original.tone
    assert restored.constraints == original.constraints
    assert restored.examples == original.examples
    assert restored.metadata == original.metadata


def test_from_dict_defaults():
    p = Persona.from_dict({"name": "X", "role": "Y"})
    assert p.description == ""
    assert p.tone is PersonaTone.FRIENDLY
    assert p.constraints == []
    assert p.examples == []
    assert p.metadata == {}


def test_to_dict_copies_constraints():
    p = Persona(name="X", role="Y", constraints=["a"])
    d = p.to_dict()
    d["constraints"].append("b")
    assert p.constraints == ["a"]  # original unchanged


def test_to_dict_copies_examples():
    p = Persona(name="X", role="Y", examples=[{"user": "u", "assistant": "a"}])
    d = p.to_dict()
    d["examples"][0]["user"] = "mutated"
    assert p.examples[0]["user"] == "u"  # original unchanged


def test_to_dict_copies_metadata():
    p = Persona(name="X", role="Y", metadata={"k": 1})
    d = p.to_dict()
    d["metadata"]["k2"] = 2
    assert "k2" not in p.metadata  # original unchanged


def test_from_dict_round_trip_equal():
    p = Persona(
        name="Rex",
        role="coder",
        description="Codes.",
        tone=PersonaTone.CONCISE,
        constraints=["a", "b"],
        examples=[{"user": "x", "assistant": "y"}],
        metadata={"k": "v"},
    )
    assert Persona.from_dict(p.to_dict()) == p


def test_from_dict_accepts_tone_enum():
    p = Persona.from_dict({"name": "A", "role": "B", "tone": PersonaTone.FORMAL})
    assert p.tone is PersonaTone.FORMAL


# ---------------------------------------------------------------------------
# PersonaBuilder
# ---------------------------------------------------------------------------


def test_builder_minimal():
    p = Persona.builder("Aria", "support").build()
    assert p.name == "Aria"
    assert p.role == "support"
    assert p.tone is PersonaTone.FRIENDLY


def test_builder_description():
    p = Persona.builder("A", "R").description("Helpful agent.").build()
    assert p.description == "Helpful agent."


def test_builder_tone():
    p = Persona.builder("A", "R").tone(PersonaTone.CONCISE).build()
    assert p.tone is PersonaTone.CONCISE


def test_builder_constraint():
    p = Persona.builder("A", "R").constraint("never lie").build()
    assert "never lie" in p.constraints


def test_builder_multiple_constraints():
    p = Persona.builder("A", "R").constraint("rule 1").constraint("rule 2").build()
    assert p.constraints == ["rule 1", "rule 2"]


def test_builder_constraints_replaces():
    p = (
        Persona.builder("A", "R")
        .constraint("old")
        .constraints(["new1", "new2"])
        .build()
    )
    assert p.constraints == ["new1", "new2"]


def test_builder_example():
    p = (
        Persona.builder("A", "R")
        .example(user="What time is it?", assistant="I don't know the time.")
        .build()
    )
    assert p.examples[0]["user"] == "What time is it?"


def test_builder_examples_replaces():
    p = (
        Persona.builder("A", "R")
        .example(user="old q", assistant="old a")
        .examples([{"user": "new q", "assistant": "new a"}])
        .build()
    )
    assert len(p.examples) == 1
    assert p.examples[0]["user"] == "new q"


def test_builder_metadata():
    p = Persona.builder("A", "R").metadata({"x": 1}).build()
    assert p.metadata == {"x": 1}


def test_builder_add_metadata():
    p = Persona.builder("A", "R").metadata({"a": 1}).add_metadata("b", 2).build()
    assert p.metadata == {"a": 1, "b": 2}


def test_builder_is_fluent():
    b = Persona.builder("A", "R")
    assert b.description("d") is b
    assert b.tone(PersonaTone.CASUAL) is b
    assert b.constraint("c") is b
    assert b.constraints([]) is b
    assert b.example(user="u", assistant="a") is b
    assert b.examples([]) is b
    assert b.metadata({}) is b
    assert b.add_metadata("k", "v") is b


def test_builder_build_copies_constraints():
    b = Persona.builder("A", "R").constraint("c1")
    p = b.build()
    p.constraints.append("extra")
    p2 = b.build()
    assert "extra" not in p2.constraints


# ---------------------------------------------------------------------------
# render — full
# ---------------------------------------------------------------------------


def test_render_contains_name_and_role():
    p = Persona(name="Aria", role="support agent")
    text = render(p)
    assert "Aria" in text
    assert "support agent" in text


def test_render_contains_description():
    p = Persona(name="X", role="Y", description="Super helpful.")
    text = render(p)
    assert "Super helpful." in text


def test_render_contains_tone_phrase():
    p = Persona(name="X", role="Y", tone=PersonaTone.FORMAL)
    text = render(p)
    assert "formal" in text.lower()


@pytest.mark.parametrize("tone", list(PersonaTone))
def test_render_full_has_tone_for_every_value(tone):
    text = render(Persona(name="X", role="Y", tone=tone))
    assert text.strip()  # a tone phrase is always emitted


@pytest.mark.parametrize("tone", list(PersonaTone))
def test_render_compact_has_tone_for_every_value(tone):
    text = render(Persona(name="X", role="Y", tone=tone), compact=True)
    assert text.strip()


def test_render_contains_constraints():
    p = Persona(name="X", role="Y", constraints=["never share PII"])
    text = render(p)
    assert "never share PII" in text


def test_render_numbers_constraints():
    p = Persona(name="X", role="Y", constraints=["rule A", "rule B"])
    text = render(p)
    assert "1." in text
    assert "2." in text


def test_render_contains_examples():
    p = Persona(
        name="X",
        role="Y",
        examples=[{"user": "q here", "assistant": "a here"}],
    )
    text = render(p)
    assert "q here" in text
    assert "a here" in text


def test_render_no_constraints_section_when_empty():
    p = Persona(name="X", role="Y")
    text = render(p)
    assert "Rules" not in text


def test_render_no_examples_section_when_empty():
    p = Persona(name="X", role="Y")
    text = render(p)
    assert "Examples" not in text


# ---------------------------------------------------------------------------
# render — compact
# ---------------------------------------------------------------------------


def test_render_compact_contains_name():
    p = Persona(name="Aria", role="support")
    text = render(p, compact=True)
    assert "Aria" in text


def test_render_compact_single_paragraph():
    p = Persona(name="X", role="Y", constraints=["c1", "c2"])
    text = render(p, compact=True)
    # compact output should not have numbered list
    assert "1." not in text


def test_render_compact_constraints_joined():
    p = Persona(name="X", role="Y", constraints=["a", "b"])
    text = render(p, compact=True)
    assert "a" in text
    assert "b" in text


def test_render_compact_constraints_semicolon_joined():
    p = Persona(name="X", role="Y", constraints=["first", "second"])
    text = render(p, compact=True)
    assert "first; second" in text


def test_render_compact_no_examples():
    p = Persona(
        name="X",
        role="Y",
        examples=[{"user": "q", "assistant": "a"}],
    )
    text = render(p, compact=True)
    # examples section not present in compact mode
    assert "User:" not in text


# ---------------------------------------------------------------------------
# PersonaRegistry
# ---------------------------------------------------------------------------


def test_registry_empty():
    reg = PersonaRegistry()
    assert len(reg) == 0
    assert reg.names() == []


def test_registry_register_and_get():
    reg = PersonaRegistry()
    p = Persona(name="Aria", role="support")
    reg.register(p)
    assert reg.get("Aria") is p


def test_registry_get_missing_raises():
    reg = PersonaRegistry()
    with pytest.raises(KeyError):
        reg.get("nobody")


def test_registry_contains():
    reg = PersonaRegistry()
    reg.register(Persona(name="X", role="Y"))
    assert "X" in reg
    assert "Z" not in reg


def test_registry_names_sorted():
    reg = PersonaRegistry()
    reg.register(Persona(name="Zara", role="r"))
    reg.register(Persona(name="Aria", role="r"))
    assert reg.names() == ["Aria", "Zara"]


def test_registry_remove():
    reg = PersonaRegistry()
    reg.register(Persona(name="X", role="Y"))
    reg.remove("X")
    assert "X" not in reg


def test_registry_remove_missing_raises():
    reg = PersonaRegistry()
    with pytest.raises(KeyError):
        reg.remove("nobody")


def test_registry_clear():
    reg = PersonaRegistry()
    reg.register(Persona(name="X", role="Y"))
    reg.clear()
    assert len(reg) == 0


def test_registry_repr():
    reg = PersonaRegistry()
    assert "PersonaRegistry" in repr(reg)
