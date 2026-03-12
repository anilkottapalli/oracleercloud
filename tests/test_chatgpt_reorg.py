from pathlib import Path


def test_chatgpt_app_template_exists():
    root = Path(__file__).resolve().parents[1]
    assert (root / "chatgpt_app" / "openai-app.template.json").exists()


def test_instruction_bundle_exists():
    root = Path(__file__).resolve().parents[1]
    assert (root / "instruction_bundle" / "clarification-policy.md").exists()
