"""Define and render AI agent personas into system prompts.

A :class:`Persona` captures everything needed to give an LLM a consistent
identity: its name, role, tone, behavioural constraints, and worked examples.
:func:`render` converts a persona to a ready-to-use system prompt string.

:class:`PersonaBuilder` provides a fluent construction API.
:class:`PersonaRegistry` stores named personas so they can be looked up by
name at runtime.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PersonaTone(str, Enum):
    """Communication tone for the persona's responses.

    Values are lowercase so they round-trip cleanly through JSON.
    """

    FORMAL = "formal"
    CASUAL = "casual"
    TECHNICAL = "technical"
    FRIENDLY = "friendly"
    CONCISE = "concise"


@dataclass
class Persona:
    """A structured definition of an AI agent's identity.

    Attributes:
        name: The agent's display name.
        role: Short description of what the agent does
            (e.g. ``"customer support specialist"``).
        description: Longer free-text about the agent's background or purpose.
        tone: Communication style.
        constraints: Rules the agent must follow (e.g. ``"never share PII"``).
        examples: Worked input/output pairs shown in the system prompt.
        metadata: Arbitrary extra data not rendered into the prompt.
    """

    name: str
    role: str
    description: str = ""
    tone: PersonaTone = PersonaTone.FRIENDLY
    constraints: list[str] = field(default_factory=list)
    examples: list[dict[str, str]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict."""
        return {
            "name": self.name,
            "role": self.role,
            "description": self.description,
            "tone": self.tone.value,
            "constraints": list(self.constraints),
            "examples": [dict(e) for e in self.examples],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Persona:
        """Reconstruct a :class:`Persona` from a plain dict."""
        return cls(
            name=data["name"],
            role=data["role"],
            description=data.get("description", ""),
            tone=PersonaTone(data.get("tone", PersonaTone.FRIENDLY.value)),
            constraints=list(data.get("constraints") or []),
            examples=[dict(e) for e in (data.get("examples") or [])],
            metadata=dict(data.get("metadata") or {}),
        )

    # ------------------------------------------------------------------
    # Builder factory
    # ------------------------------------------------------------------

    @classmethod
    def builder(cls, name: str, role: str) -> PersonaBuilder:
        """Return a :class:`PersonaBuilder` pre-seeded with *name* and *role*."""
        return PersonaBuilder(name, role)

    def __repr__(self) -> str:
        return (
            f"Persona(name={self.name!r}, role={self.role!r}, tone={self.tone.value!r})"
        )


class PersonaBuilder:
    """Fluent builder for :class:`Persona`.

    Args:
        name: The agent's display name.
        role: Short role description.

    Example::

        persona = (
            Persona.builder("Aria", "customer support specialist")
            .description("Aria helps users with billing and account issues.")
            .tone(PersonaTone.FRIENDLY)
            .constraint("Never share account passwords.")
            .constraint("Always escalate fraud reports to Tier 2.")
            .example(user="How do I reset my password?",
                     assistant="Click 'Forgot password' on the login page.")
            .build()
        )
    """

    def __init__(self, name: str, role: str) -> None:
        self._name = name
        self._role = role
        self._description = ""
        self._tone = PersonaTone.FRIENDLY
        self._constraints: list[str] = []
        self._examples: list[dict[str, str]] = []
        self._metadata: dict[str, Any] = {}

    def description(self, text: str) -> PersonaBuilder:
        """Set the persona description."""
        self._description = text
        return self

    def tone(self, tone: PersonaTone) -> PersonaBuilder:
        """Set the communication tone."""
        self._tone = tone
        return self

    def constraint(self, rule: str) -> PersonaBuilder:
        """Append a single constraint rule."""
        self._constraints.append(rule)
        return self

    def constraints(self, rules: list[str]) -> PersonaBuilder:
        """Replace the constraint list."""
        self._constraints = list(rules)
        return self

    def example(self, *, user: str, assistant: str) -> PersonaBuilder:
        """Append a worked input/output example."""
        self._examples.append({"user": user, "assistant": assistant})
        return self

    def examples(self, pairs: list[dict[str, str]]) -> PersonaBuilder:
        """Replace the example list."""
        self._examples = [dict(e) for e in pairs]
        return self

    def metadata(self, meta: dict[str, Any]) -> PersonaBuilder:
        """Set the metadata dict."""
        self._metadata = dict(meta)
        return self

    def add_metadata(self, key: str, value: Any) -> PersonaBuilder:
        """Add or update a single metadata key."""
        self._metadata[key] = value
        return self

    def build(self) -> Persona:
        """Construct and return the :class:`Persona`."""
        return Persona(
            name=self._name,
            role=self._role,
            description=self._description,
            tone=self._tone,
            constraints=list(self._constraints),
            examples=[dict(e) for e in self._examples],
            metadata=dict(self._metadata),
        )


def render(persona: Persona, *, compact: bool = False) -> str:
    """Render *persona* to a system prompt string.

    Args:
        persona: The persona to render.
        compact: If ``True``, emit a shorter single-paragraph prompt
            suitable for tight context windows.

    Returns:
        A ready-to-use system prompt string.
    """
    if compact:
        return _render_compact(persona)
    return _render_full(persona)


def _render_full(persona: Persona) -> str:
    parts: list[str] = []

    # Header
    parts.append(f"You are {persona.name}, {persona.role}.")

    if persona.description:
        parts.append(persona.description)

    # Tone
    tone_phrases = {
        PersonaTone.FORMAL: "Respond in a formal, professional tone.",
        PersonaTone.CASUAL: "Respond in a casual, conversational tone.",
        PersonaTone.TECHNICAL: "Respond in a precise, technical tone.",
        PersonaTone.FRIENDLY: "Respond in a warm and friendly tone.",
        PersonaTone.CONCISE: "Keep responses brief and to the point.",
    }
    parts.append(tone_phrases[persona.tone])

    # Constraints
    if persona.constraints:
        parts.append("Rules you must follow:")
        for i, rule in enumerate(persona.constraints, 1):
            parts.append(f"  {i}. {rule}")

    # Examples
    if persona.examples:
        parts.append("Examples:")
        for ex in persona.examples:
            parts.append(f"  User: {ex['user']}")
            parts.append(f"  Assistant: {ex['assistant']}")

    return "\n".join(parts)


def _render_compact(persona: Persona) -> str:
    bits: list[str] = [f"You are {persona.name}, {persona.role}."]
    if persona.description:
        bits.append(persona.description)
    tone_short = {
        PersonaTone.FORMAL: "Be formal and professional.",
        PersonaTone.CASUAL: "Be casual and conversational.",
        PersonaTone.TECHNICAL: "Be precise and technical.",
        PersonaTone.FRIENDLY: "Be warm and friendly.",
        PersonaTone.CONCISE: "Be brief.",
    }
    bits.append(tone_short[persona.tone])
    if persona.constraints:
        rules = "; ".join(persona.constraints)
        bits.append(f"Rules: {rules}.")
    return " ".join(bits)


class PersonaRegistry:
    """A registry of named :class:`Persona` objects.

    Example::

        registry = PersonaRegistry()
        registry.register(aria_persona)
        persona = registry.get("Aria")
    """

    def __init__(self) -> None:
        self._personas: dict[str, Persona] = {}

    def register(self, persona: Persona) -> None:
        """Register *persona* under its name."""
        self._personas[persona.name] = persona

    def get(self, name: str) -> Persona:
        """Return the persona with *name*.

        Raises:
            KeyError: If no persona with that name is registered.
        """
        if name not in self._personas:
            raise KeyError(f"No persona registered with name {name!r}.")
        return self._personas[name]

    def names(self) -> list[str]:
        """Sorted list of registered persona names."""
        return sorted(self._personas)

    def __contains__(self, name: str) -> bool:
        return name in self._personas

    def __len__(self) -> int:
        return len(self._personas)

    def remove(self, name: str) -> None:
        """Remove the persona with *name*.

        Raises:
            KeyError: If not registered.
        """
        if name not in self._personas:
            raise KeyError(f"No persona registered with name {name!r}.")
        del self._personas[name]

    def clear(self) -> None:
        """Remove all registered personas."""
        self._personas.clear()

    def __repr__(self) -> str:
        return f"PersonaRegistry(names={self.names()!r})"
