# agent-persona

Define and render AI agent personas into system prompts.

Capture an agent's name, role, tone, constraints, and worked examples in a structured `Persona` object, then call `render()` to get a ready-to-use system prompt string.

## Install

```bash
pip install agent-persona
```

## Quick start

```python
from agent_persona import Persona, PersonaTone, render

persona = (
    Persona.builder("Aria", "customer support specialist")
    .description("Aria helps users with billing and account questions.")
    .tone(PersonaTone.FRIENDLY)
    .constraint("Never share account passwords or PII.")
    .constraint("Escalate fraud reports to Tier 2.")
    .example(
        user="How do I reset my password?",
        assistant="Click 'Forgot password' on the login page.",
    )
    .build()
)

system_prompt = render(persona)
compact_prompt = render(persona, compact=True)
```

## API

### `PersonaTone`

`FORMAL` · `CASUAL` · `TECHNICAL` · `FRIENDLY` · `CONCISE`

### `Persona`

| Attribute | Type | Description |
|-----------|------|-------------|
| `name` | `str` | Agent display name |
| `role` | `str` | Short role description |
| `description` | `str` | Longer background text |
| `tone` | `PersonaTone` | Communication style |
| `constraints` | `list[str]` | Rules the agent must follow |
| `examples` | `list[dict]` | `{"user": ..., "assistant": ...}` pairs |
| `metadata` | `dict` | Extra data (not rendered) |

Serialisation: `to_dict()` / `Persona.from_dict(d)`

### `PersonaBuilder`

```python
Persona.builder(name, role)
  .description(text)
  .tone(PersonaTone.FORMAL)
  .constraint(rule)          # append one rule
  .constraints([...])        # replace list
  .example(user=..., assistant=...)
  .examples([...])
  .metadata({...})
  .add_metadata(key, value)
  .build()                   # → Persona
```

### `render(persona, *, compact=False)`

- `compact=False` (default): multi-line prompt with numbered constraints and example blocks
- `compact=True`: single-paragraph prompt for tight context windows

### `PersonaRegistry`

```python
registry = PersonaRegistry()
registry.register(persona)
registry.get("Aria")     # → Persona
registry.names()         # sorted list
"Aria" in registry       # True/False
registry.remove("Aria")
registry.clear()
```

## License

MIT
