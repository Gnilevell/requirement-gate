import re
import unittest
from pathlib import Path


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


def _parse_metadata(content: str) -> dict[str, dict[str, object]]:
    metadata: dict[str, dict[str, object]] = {}
    section: str | None = None

    for line_number, line in enumerate(content.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        section_match = re.fullmatch(r"([a-z_]+):", line)
        if section_match:
            section = section_match.group(1)
            metadata[section] = {}
            continue

        field_match = re.fullmatch(r'  ([a-z_]+): (?:("[^"]*")|(true|false))', line)
        if section is None or field_match is None:
            raise AssertionError(f"invalid metadata indentation or value on line {line_number}")

        key, quoted_value, boolean_value = field_match.groups()
        value: object = (
            quoted_value[1:-1] if quoted_value is not None else boolean_value == "true"
        )
        metadata[section][key] = value

    return metadata


class SkillContractTest(unittest.TestCase):
    def test_skill_entrypoint_contract(self) -> None:
        frontmatter, body = _skill_parts()

        self.assertEqual(set(frontmatter), {"name", "description"})
        self.assertEqual(frontmatter["name"], "requirement-gate")
        self.assertTrue(
            frontmatter["description"].startswith("Use when"),
            "description must start with 'Use when'",
        )
        self.assertNotIn("existing product knowledge", frontmatter["description"])

        conclusion_line = next(line for line in body.splitlines() if "只给出" in line)
        conclusion_labels = set(re.findall(r"“([^”]+)”", conclusion_line))
        self.assertEqual(conclusion_labels, {"通过", "补充信息后通过", "暂缓", "不通过"})
        self.assertIn("3–5", body)
        self.assertIn("产品功能知识库", body)
        self.assertIn("PM Make", body)

    def test_reference_routes_are_explicit(self) -> None:
        _, body = _skill_parts()
        reference_links = set(
            re.findall(r"\[[^]]+\]\((references/[^)\s]+\.md)\)", body)
        )

        self.assertEqual(
            reference_links,
            {
                "references/evaluation-framework.md",
                "references/knowledge-base-guide.md",
                "references/question-playbook.md",
                "references/output-templates.md",
                "references/examples.md",
            },
        )

    def test_agent_metadata_contract(self) -> None:
        content = (SKILL_DIR / "agents" / "openai.yaml").read_text(encoding="utf-8")
        metadata = _parse_metadata(content)
        interface = metadata["interface"]

        self.assertEqual(interface["display_name"], "Requirement Gate")
        self.assertIn("产品需求", interface["short_description"])
        self.assertIn("通过", interface["short_description"])
        self.assertIn("追问", interface["short_description"])
        self.assertIn("$requirement-gate", interface["default_prompt"])
        self.assertIn("assess", interface["default_prompt"].lower())
        self.assertIs(metadata["policy"]["allow_implicit_invocation"], True)

    def test_evaluation_framework_contract(self) -> None:
        content = (SKILL_DIR / "references" / "evaluation-framework.md").read_text(
            encoding="utf-8"
        )

        for dimension in (
            "问题与目标",
            "用户与场景",
            "价值与必要性",
            "方案匹配度",
            "范围与影响",
            "关键约束与风险",
        ):
            self.assertIn(dimension, content)

        self.assertIn("可验证性检查", content)
        for depth in (
            "已有产品的小型功能或优化",
            "中型功能",
            "新产品/新业务/大型需求",
        ):
            self.assertIn(depth, content)

        decision_rules = (
            "明确硬风险 → 不通过",
            "需要研究、实验或外部验证的关键假设 → 暂缓",
            "可直接补充的重要信息 → 补充信息后通过",
            "满足最低标准 → 通过",
        )
        positions = [content.index(rule) for rule in decision_rules]
        self.assertEqual(positions, sorted(positions), "判定规则必须按优先级排列")

        self.assertIn("信息少不能单独作为不通过理由", content)
        self.assertIn("无方案不降低结论", content)
        self.assertIn("知识库未找到不代表不存在", content)
        self.assertIn("不通过只允许基于明确证据", content)
