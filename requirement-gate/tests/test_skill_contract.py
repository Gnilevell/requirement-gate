from pathlib import Path
import unittest


SKILL_DIR = Path(__file__).resolve().parents[1]


def _parse_flat_yaml(block: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in block.splitlines():
        if not line.strip() or line.startswith(" "):
            continue
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip()] = value.strip().strip('"')
    return values


def _skill_parts() -> tuple[dict[str, str], str]:
    content = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    opening, frontmatter, body = content.split("---", 2)
    assert opening == ""
    return _parse_flat_yaml(frontmatter), body


class SkillContractTest(unittest.TestCase):
    def test_skill_entrypoint_contract(self) -> None:
        frontmatter, body = _skill_parts()

        self.assertEqual(set(frontmatter), {"name", "description"})
        self.assertEqual(frontmatter["name"], "requirement-gate")
        self.assertTrue(frontmatter["description"].startswith("Use when"))
        for conclusion in ("通过", "补充信息后通过", "暂缓", "不通过"):
            self.assertIn(conclusion, body)
        self.assertIn("3–5", body)
        self.assertIn("产品功能知识库", body)
        self.assertIn("PM Make", body)

    def test_agent_metadata_contract(self) -> None:
        metadata = (SKILL_DIR / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn('display_name: "Requirement Gate"', metadata)
        self.assertIn(
            'short_description: "判断产品需求是否合理、信息是否足以通过，并生成必要追问"',
            metadata,
        )
        self.assertIn(
            'default_prompt: "Use $requirement-gate to assess whether this product '
            'requirement should pass and identify only the information that must be added."',
            metadata,
        )
        self.assertIn("allow_implicit_invocation: true", metadata)
