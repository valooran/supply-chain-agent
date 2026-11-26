from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).parent


def load_prompt(name: str, **variables) -> str:
    text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    return Template(text).substitute(**variables)