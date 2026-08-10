import re
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
EVALUATION_DIMENSION_KEYWORDS = {
    "问题与目标": (("问题",), ("目标",)),
    "用户与场景": (("用户",), ("场景",)),
    "价值与必要性": (("价值",), ("因果",)),
    "方案匹配度": (("方案",), ("无方案", "冲突")),
    "范围与影响": (("核心变化",), ("主要对象",)),
    "关键约束与风险": (("权限", "数据"), ("待验证",)),
}
HARD_REJECTION_KEYWORDS = {
    "不可调整规则": ("不可调整", "规则"),
    "核心能力不可得": ("核心能力", "不可获得"),
    "问题不存在": ("问题", "不存在"),
    "现有功能完整满足": ("现有功能", "完整满足"),
    "方案目标不可调整矛盾": ("方案", "目标", "不可调整", "矛盾"),
    "不可规避负面影响": ("不可规避", "负面影响"),
}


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


def _markdown_section(content: str, heading: str) -> str:
    lines = content.splitlines()
    marker = f"## {heading}"
    try:
        start = lines.index(marker) + 1
    except ValueError as error:
        raise AssertionError(f"missing Markdown section: {heading}") from error

    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start:end])


def _markdown_table(section: str) -> tuple[list[str], list[list[str]]]:
    table_lines = [
        line.strip() for line in section.splitlines() if line.strip().startswith("|")
    ]
    assert len(table_lines) >= 3, "section must contain a Markdown table"
    cells = [
        [cell.strip() for cell in line.strip("|").split("|")] for line in table_lines
    ]
    assert all(cell == "---" for cell in cells[1]), "invalid Markdown table divider"
    return cells[0], cells[2:]


def validate_evaluation_framework(content: str) -> None:
    errors: list[str] = []
    dimensions_section = _markdown_section(content, "六维评估")
    header, rows = _markdown_table(dimensions_section)

    expected_header = ["维度", "判断内容", "最低判断要求"]
    if header != expected_header:
        errors.append(f"six-dimension table header must be {expected_header!r}")

    for row in rows:
        if len(row) != 3:
            errors.append(f"six-dimension table row must have exactly 3 columns: {row!r}")

    dimensions = {row[0] for row in rows if row}
    expected_dimensions = set(EVALUATION_DIMENSION_KEYWORDS)
    if len(rows) != len(expected_dimensions) or dimensions != expected_dimensions:
        errors.append("six-dimension table must contain exactly the six required dimensions")

    rows_by_dimension = {row[0]: row for row in rows if len(row) == 3}
    for dimension, column_keywords in EVALUATION_DIMENSION_KEYWORDS.items():
        row = rows_by_dimension.get(dimension)
        if row is None:
            continue
        for column, value, keywords in zip(expected_header[1:], row[1:], column_keywords):
            if not value:
                errors.append(f"{dimension} {column} must not be empty")
            for keyword in keywords:
                if keyword not in value:
                    errors.append(f"{dimension} {column} is missing keyword: {keyword}")

    constraint_rules = (
        "标为待验证只代表已识别",
        "若该约束的结果会影响结论",
        "可直接询问提出者或从已有材料获得",
        "补充信息后通过",
        "需要研究、实验或外部验证",
        "暂缓",
    )
    for rule in constraint_rules:
        if rule not in dimensions_section:
            errors.append(f"critical-constraint routing is missing: {rule}")

    decision_section = _markdown_section(content, "结论与判定顺序")
    decisions = re.findall(
        r"^(\d+)\. \*\*[^*]+ → (不通过|暂缓|补充信息后通过|通过)\*\*",
        decision_section,
        flags=re.MULTILINE,
    )
    expected_decisions = [
        ("1", "不通过"),
        ("2", "暂缓"),
        ("3", "补充信息后通过"),
        ("4", "通过"),
    ]
    if decisions != expected_decisions:
        errors.append(f"decision order must be {expected_decisions!r}")

    hard_rejection_section = _markdown_section(content, "硬性不通过条件")
    if "明确证据" not in hard_rejection_section:
        errors.append("hard-rejection rules must require explicit evidence")

    hard_rejection_rules = [
        line[2:].strip()
        for line in hard_rejection_section.splitlines()
        if line.startswith("- ")
    ]
    matched_categories: list[str] = []
    for rule in hard_rejection_rules:
        matches = [
            category
            for category, keywords in HARD_REJECTION_KEYWORDS.items()
            if all(keyword in rule for keyword in keywords)
        ]
        if len(matches) != 1:
            errors.append(f"hard-rejection rule must match one category: {rule!r}")
        else:
            matched_categories.append(matches[0])

    expected_categories = set(HARD_REJECTION_KEYWORDS)
    if (
        len(hard_rejection_rules) != len(expected_categories)
        or set(matched_categories) != expected_categories
    ):
        errors.append("hard-rejection rules must cover exactly the six required categories")

    verification_section = _markdown_section(content, "可验证性检查")
    assert "可观察" in verification_section
    assert "待验证假设" in verification_section

    depth_section = _markdown_section(content, "自适应深度")
    for depth in (
        "已有产品的小型功能或优化",
        "中型功能",
        "新产品/新业务/大型需求",
    ):
        assert depth in depth_section

    guardrails_section = _markdown_section(content, "防误判规则")
    for guardrail in (
        "信息少不能单独作为不通过理由",
        "无方案不降低结论",
        "知识库未找到不代表不存在",
    ):
        assert guardrail in guardrails_section

    assert not errors, "\n".join(errors)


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
        validate_evaluation_framework(content)

    def test_evaluation_framework_rejects_mutated_decision_order(self) -> None:
        content = (SKILL_DIR / "references" / "evaluation-framework.md").read_text(
            encoding="utf-8"
        )
        mutated_content = content.replace("→ 暂缓", "→ 通过", 1)

        self.assertNotEqual(mutated_content, content)
        with self.assertRaises(AssertionError):
            validate_evaluation_framework(mutated_content)

    def test_evaluation_framework_rejects_missing_semantics(self) -> None:
        content = (SKILL_DIR / "references" / "evaluation-framework.md").read_text(
            encoding="utf-8"
        )
        mutations = {
            "empty dimension semantics": re.sub(
                r"^\| 价值与必要性 \|.*$",
                "| 价值与必要性 |  |  |",
                content,
                count=1,
                flags=re.MULTILINE,
            ),
            "empty hard-rejection rules": content.replace(
                _markdown_section(content, "硬性不通过条件"),
                "",
                1,
            ),
        }

        for mutation, mutated_content in mutations.items():
            with self.subTest(mutation=mutation):
                self.assertNotEqual(mutated_content, content)
                with self.assertRaises(AssertionError):
                    validate_evaluation_framework(mutated_content)
