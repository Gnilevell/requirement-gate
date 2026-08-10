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


def _outer_markdown_sections(content: str) -> list[tuple[str, str]]:
    lines = content.splitlines()
    in_fence = False
    starts: list[tuple[int, str]] = []

    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            match = re.fullmatch(r"## (.+)", line)
            if match is not None:
                starts.append((index, match.group(1)))

    sections: list[tuple[str, str]] = []
    for position, (start, heading) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
        sections.append((heading, "\n".join(lines[start + 1 : end])))
    return sections


def _fenced_markdown_blocks(section: str) -> list[str]:
    return re.findall(
        r"^```md\n(.*?)^```$",
        section,
        flags=re.MULTILINE | re.DOTALL,
    )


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


def validate_question_priority(content: str) -> None:
    errors: list[str] = []
    round_section = _markdown_section(content, "每轮追问")

    labels = re.findall(r"\*\*(结论影响|核心范围)\*\*", round_section)
    if labels != ["结论影响", "核心范围"]:
        errors.append("question priority must put conclusion impact before core scope")

    if not all(term in round_section for term in ("先过滤", "不会改变", "四种结论")):
        errors.append("question funnel must filter questions that cannot change a decision")
    if not all(term in round_section for term in ("同类", "不确定性")):
        errors.append("questions in the same priority class must be sorted by uncertainty")
    if re.search(r"每轮最多\s*5\s*个", round_section) is None:
        errors.append("each round must allow at most five questions")
    if re.search(
        r"只有\s*(?:1|一)\s*个关键问题[^。；]*只问\s*(?:1|一)\s*个",
        round_section,
    ) is None:
        errors.append("a single critical question must be asked alone")
    if not all(term in round_section for term in ("后续方案", "不进入本轮")):
        errors.append("solution-design questions must stay out of the current round")
    if "最后问" in round_section:
        errors.append("solution-design questions must not be a third priority class")

    assert not errors, "\n".join(errors)


def validate_output_templates(content: str) -> None:
    errors: list[str] = []
    outer_sections = _outer_markdown_sections(content)
    outer_headings = [heading for heading, _ in outer_sections]
    expected_outer_headings = [
        "输出原则",
        "固定核心",
        "通过模板",
        "补充信息后通过模板",
        "暂缓模板",
        "不通过模板",
        "参考依据",
    ]
    if outer_headings != expected_outer_headings:
        errors.append(f"outer headings must be {expected_outer_headings!r}")
    if len(outer_headings) != len(set(outer_headings)):
        errors.append("outer headings must be unique")

    sections = {heading: section for heading, section in outer_sections}
    template_names = expected_outer_headings[1:]
    templates: dict[str, str] = {}
    for name in template_names:
        section = sections.get(name)
        if section is None:
            errors.append(f"missing template section: {name}")
            continue
        blocks = _fenced_markdown_blocks(section)
        if len(blocks) != 1:
            errors.append(f"{name} must contain exactly one fenced md block")
            continue
        templates[name] = blocks[0]

    expected_user_headings = {
        "固定核心": ["需求评估结论", "需求理解", "判断依据"],
        "通过模板": ["后续分析重点"],
        "补充信息后通过模板": ["缺失信息", "通过前需补充"],
        "暂缓模板": ["待验证假设", "建议验证方式", "通过条件", "验证结果可能影响"],
        "不通过模板": ["不通过原因", "判断证据", "可调整方向"],
        "参考依据": [],
    }
    branch_headings = {
        heading
        for name, headings in expected_user_headings.items()
        if name not in ("固定核心", "参考依据")
        for heading in headings
    }
    for name, expected in expected_user_headings.items():
        template = templates.get(name)
        if template is None:
            continue
        actual = re.findall(r"^## (.+)$", template, flags=re.MULTILINE)
        if actual != expected:
            errors.append(f"{name} user headings must be {expected!r}")
        if name not in ("固定核心", "参考依据"):
            foreign = (set(actual) & branch_headings) - set(expected)
            if foreign:
                errors.append(f"{name} contains headings from another branch: {foreign!r}")

    principles = sections.get("输出原则", "")
    for rule in (
        "先固定核心",
        "按结论选择一个展开模板",
        "不要输出空章节",
        "用户先看到唯一结论",
        "不展示双维度评分",
    ):
        if rule not in principles:
            errors.append(f"missing output principle: {rule}")

    core_section = sections.get("固定核心", "")
    for rule in (
        "每次先使用三个固定标题",
        "再只追加与当前结论对应的一个分支",
        "影响结论的判断逻辑",
        "不重复资料细节",
    ):
        if rule not in core_section:
            errors.append(f"missing fixed-core responsibility: {rule}")
    if re.search(r"判断依据[^\n]*1\s*[–-]\s*2\s*个要点", core_section) is None:
        errors.append("判断依据 must use 1–2 points")
    if re.search(r"需求理解[^\n]*1\s*[–-]\s*2\s*句", core_section) is None:
        errors.append("需求理解 must use 1–2 sentences")
    if re.search(r"推测[^。\n]*(?:标明|标注)", core_section) is None:
        errors.append("inferences must be labeled")

    core_template = templates.get("固定核心")
    if core_template is not None:
        conclusion = _markdown_section(core_template, "需求评估结论")
        options = re.findall(r"`(通过|补充信息后通过|暂缓|不通过)`", conclusion)
        if options != ["通过", "补充信息后通过", "暂缓", "不通过"]:
            errors.append("conclusion placeholder must contain exactly four decisions")

    passed = sections.get("通过模板", "")
    for rule in (
        "不影响当前通过",
        "不再追问影响通过的问题",
        "仅在确实存在",
        "没有重点时省略整个章节",
    ):
        if rule not in passed:
            errors.append(f"missing passed-template rule: {rule}")

    conditional = sections.get("补充信息后通过模板", "")
    if re.search(r"问题最多\s*5\s*个", conditional) is None:
        errors.append("conditional questions must be limited to five")
    if re.search(
        r"只有\s*(?:1|一)\s*个关键问题[^。；]*只问\s*(?:1|一)\s*个",
        conditional,
    ) is None:
        errors.append("a single critical question must be asked alone")

    rejected = sections.get("不通过模板", "")
    for rule in (
        "不满足哪项通过条件",
        "命中哪类硬风险",
        "只列支持该判断的已确认事实或资料来源",
        "不重复原因解释",
    ):
        if rule not in rejected:
            errors.append(f"missing rejected-template responsibility: {rule}")

    references = sections.get("参考依据", "")
    for rule in (
        "已有材料",
        "知识库",
        "实际影响结论",
        "才显示",
        "未使用知识库",
        "有助于理解评估范围",
        "不因未使用降低结论",
    ):
        if rule not in references:
            errors.append(f"missing reference rule: {rule}")

    for forbidden in (
        "当前缺口",
        "准入",
        "排期",
        "立项",
        "是否开发",
        "是否上线",
        "开发承诺",
        "TODO",
        "TBD",
    ):
        if forbidden in content:
            errors.append(f"forbidden output-template term: {forbidden}")

    assert not errors, "\n".join(errors)


def validate_examples(content: str) -> dict[int, dict[str, str]]:
    sections = _outer_markdown_sections(content)
    assert len(sections) == 10, "examples must contain exactly ten cases"

    case_numbers: list[int] = []
    cases: dict[int, dict[str, str]] = {}
    for heading, section in sections:
        heading_match = re.fullmatch(r"案例 (\d+)：.+", heading)
        assert heading_match is not None, f"invalid case heading: {heading}"
        number = int(heading_match.group(1))
        case_numbers.append(number)

        raw_fields = re.findall(
            r"^- \*\*([^*]+)\*\*：?(.+)$",
            section,
            flags=re.MULTILINE,
        )
        fields = [(field.removesuffix("："), value) for field, value in raw_fields]
        assert len(fields) == len(dict(fields)), f"案例 {number} 字段重复"
        cases[number] = dict(fields)
        decision_field = "期望行为" if number == 10 else "期望结论"
        assert set(cases[number]) == {
            "输入",
            decision_field,
            "判断依据",
            "禁止误判",
        }, f"案例 {number} 字段不符合契约"

    assert case_numbers == list(range(1, 11)), "case numbers must be 1 through 10"
    return cases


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
        self.assertRegex(body, r"每轮最多提出\s*5\s*个")
        self.assertRegex(
            body,
            r"只有\s*(?:1|一)\s*个关键问题[^。；]*只问\s*(?:1|一)\s*个",
        )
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

    def test_question_playbook_contract(self) -> None:
        content = (SKILL_DIR / "references" / "question-playbook.md").read_text(
            encoding="utf-8"
        )

        boundary_section = _markdown_section(content, "判断边界")
        for conclusion in ("通过", "补充信息后通过", "暂缓", "不通过"):
            self.assertIn(conclusion, boundary_section)
        self.assertIn("不同答案会改变上述结论", boundary_section)
        for term in ("不同答案", "不会改变", "四种结论", "判定结果", "留给后续分析"):
            self.assertIn(term, boundary_section)
        self.assertIn("页面、字段", boundary_section)
        self.assertIn("不要把解决方案细节当作初筛问题", boundary_section)
        self.assertIn("搜索采用精确还是模糊", boundary_section)
        self.assertIn("已知的合规或数据限制", boundary_section)

        discovery_section = _markdown_section(content, "发现与排序")
        discovery_steps = re.findall(
            r"^(\d+)\. \*\*([^*]+)\*\*：(.+)$",
            discovery_section,
            flags=re.MULTILINE,
        )
        self.assertEqual(
            [(number, title) for number, title, _ in discovery_steps],
            [
                ("1", "形成候选约束"),
                ("2", "寻找证据"),
                ("3", "过滤"),
                ("4", "排序与提问"),
            ],
        )
        discovery_details = {title: detail for _, title, detail in discovery_steps}
        for source in ("动作", "业务对象", "角色", "目标"):
            self.assertIn(source, discovery_details["形成候选约束"])
        for source in ("上下文", "已有材料", "可选知识库"):
            self.assertIn(source, discovery_details["寻找证据"])
        for term in ("不同答案", "不会改变", "四种结论"):
            self.assertIn(term, discovery_details["过滤"])
        for term in ("结论影响", "核心范围", "同类", "不确定性"):
            self.assertIn(term, discovery_details["排序与提问"])
        self.assertIn("未知信息不补造", discovery_section)

        clues_section = _markdown_section(content, "常见线索")
        clue_header, clue_rows = _markdown_table(clues_section)
        self.assertEqual(clue_header, ["线索", "重点核查"])
        self.assertEqual(len(clue_rows), 6)
        expected_clues = {
            "自动 / 推荐 / 生成": ("数据存在", "数据质量", "结果解释"),
            "审批 / 发布 / 删除 / 导出": ("权限", "状态", "审计"),
            "用户信息 / 画像 / 定位": ("隐私", "授权", "数据使用范围"),
            "同步 / 接入 / 推送": ("外部系统或依赖", "接口能力", "失败处理"),
            "批量 / 全量 / 实时": ("操作风险", "规模", "业务时效"),
            "退款 / 结算 / 合同": ("规则", "法律", "不可逆"),
        }
        self.assertEqual({row[0] for row in clue_rows}, set(expected_clues))
        for clue, expected_terms in expected_clues.items():
            row = next(row for row in clue_rows if row[0] == clue)
            for term in expected_terms:
                self.assertIn(term, row[1])

        validate_question_priority(content)
        round_section = _markdown_section(content, "每轮追问")
        self.assertIn("不问上下文、已有材料或可选知识库已经给出的信息", round_section)
        self.assertIn("不问页面布局、字段文案", round_section)

        template_section = _markdown_section(content, "问题模板")
        template_header, template_rows = _markdown_table(template_section)
        self.assertEqual(template_header, ["约束类别", "问题模板"])
        self.assertEqual(
            {row[0] for row in template_rows},
            {"权限", "数据", "业务规则", "状态", "依赖", "风险", "异常"},
        )
        self.assertTrue(
            all(len(row) == 2 and row[1].endswith("？") for row in template_rows)
        )

        writing_section = _markdown_section(content, "写法")
        for rule in (
            "一个问题只确认一个事实",
            "使用业务语言",
            "选项不暗示未确认的事实",
            "不要求对方理解或使用 JTBD、MVP、信息架构术语",
            "每个问题都要对应一项缺失信息或关键约束",
        ):
            self.assertIn(rule, writing_section)

    def test_knowledge_base_guide_contract(self) -> None:
        content = (SKILL_DIR / "references" / "knowledge-base-guide.md").read_text(
            encoding="utf-8"
        )

        boundary_section = _markdown_section(content, "使用边界")
        for rule in (
            "可选增强能力",
            "只有用户提供、已关联或授权访问时才使用",
            "不作为通过的前置条件",
        ):
            self.assertIn(rule, boundary_section)

        retrieval_section = _markdown_section(content, "检索与用途")
        self.assertIn("按需求概念检索", retrieval_section)
        for dimension in ("产品模块", "用户角色", "业务对象", "操作动作"):
            self.assertIn(dimension, retrieval_section)
        for target in (
            "已有功能与边界",
            "角色权限",
            "流程状态",
            "数据来源",
            "业务规则",
            "历史需求",
            "限制、风险与依赖",
        ):
            self.assertIn(target, retrieval_section)
        for purpose in (
            "发现重复功能",
            "规则冲突",
            "影响范围",
            "数据与权限条件",
            "可复用能力",
        ):
            self.assertIn(purpose, retrieval_section)

        evidence_section = _markdown_section(content, "证据等级")
        evidence_header, evidence_rows = _markdown_table(evidence_section)
        self.assertEqual(evidence_header, ["优先级", "证据", "使用规则"])
        self.assertEqual(
            [row[1] for row in evidence_rows],
            [
                "当前生效的规则与权限",
                "已确认的产品/需求文档",
                "接口与数据结构",
                "历史方案与会议纪要",
                "Agent 推测",
            ],
        )
        self.assertIn("推测不能当作事实", evidence_section)

        conflict_section = _markdown_section(content, "冲突与结果处理")
        self.assertIn("资料冲突时不得自行选择", conflict_section)
        self.assertIn("列出冲突并确认", conflict_section)
        self.assertIn("“未找到”不能据此判断能力不存在", conflict_section)
        self.assertIn("过期资料标记风险", conflict_section)
        self.assertIn("只展示会影响结论的资料", conflict_section)
        for field in ("资料名", "有效性", "与结论的关系"):
            self.assertIn(field, conflict_section)

        degradation_section = _markdown_section(content, "降级处理")
        degradation_header, degradation_rows = _markdown_table(degradation_section)
        self.assertEqual(degradation_header, ["状态", "处理", "对结论的影响"])
        rows_by_status = {row[0]: row for row in degradation_rows}
        self.assertEqual(set(rows_by_status), {"未关联", "不可用", "无结果", "冲突"})
        for status in ("未关联", "不可用", "无结果"):
            self.assertIn("不得自动降低通过结论", rows_by_status[status][2])
        conflict_rule = " ".join(rows_by_status["冲突"][1:])
        for rule in (
            "权威材料或负责人直接澄清",
            "补充信息后通过",
            "需要研究或验证",
            "暂缓",
        ):
            self.assertIn(rule, conflict_rule)

        decision_section = _markdown_section(content, "判定影响")
        self.assertIn("已有功能完整满足", decision_section)
        self.assertIn("新增需求判为不通过", decision_section)
        self.assertIn("现有路径", decision_section)

    def test_output_templates_contract(self) -> None:
        content = (SKILL_DIR / "references" / "output-templates.md").read_text(
            encoding="utf-8"
        )
        validate_output_templates(content)

    def test_examples_cover_acceptance_cases(self) -> None:
        content = (SKILL_DIR / "references" / "examples.md").read_text(
            encoding="utf-8"
        )
        cases = validate_examples(content)

        expected_decisions = {
            1: "通过",
            2: "暂缓",
            3: "补充信息后通过",
            4: "不通过",
            5: "通过",
            6: "补充信息后通过",
            7: "不通过",
            8: "通过",
            9: "通过",
        }
        for number, decision in expected_decisions.items():
            self.assertEqual(cases[number]["期望结论"], decision)
        self.assertEqual(cases[10]["期望行为"], "拆分后分别判断")
        self.assertNotIn("期望结论", cases[10])
        self.assertEqual(
            set(expected_decisions.values()),
            {"通过", "补充信息后通过", "暂缓", "不通过"},
        )

        expected_semantics = {
            1: {
                "判断依据": ("小型搜索",),
                "禁止误判": ("JTBD", "MVP", "完整流程", "精确还是模糊"),
            },
            2: {
                "判断依据": ("价值关键假设", "验证"),
                "禁止误判": ("描述完整", "通过"),
            },
            3: {
                "判断依据": ("权限", "数据范围"),
                "禁止误判": ("信息少", "不通过", "文件格式", "异步方式"),
            },
            4: {
                "输入": ("当前生效", "本需求范围内不可调整", "隐私", "权限", "审核角色"),
                "判断依据": ("权限", "敏感数据", "不可调整", "硬冲突", "审核角色"),
                "禁止误判": ("脱敏", "角色调整"),
            },
            5: {
                "判断依据": ("保存筛选条件",),
                "禁止误判": ("知识库不可用", "降低结论"),
            },
            6: {
                "判断依据": ("权威规则", "负责人", "直接澄清"),
                "禁止误判": ("自行选择",),
            },
            7: {
                "判断依据": ("现有功能", "完整满足", "现有路径"),
                "禁止误判": ("真实差异", "重新判断"),
            },
            8: {
                "判断依据": ("缺货汇总", "群消息", "PM Make"),
                "禁止误判": ("本 Skill", "完整定型"),
            },
            9: {
                "判断依据": ("问题", "无方案"),
                "禁止误判": ("无方案", "降低结论"),
            },
            10: {
                "判断依据": ("订单搜索通过", "数据可得性", "价值", "验证", "暂缓"),
                "禁止误判": ("统一", "第五结论"),
            },
        }
        for number, field_expectations in expected_semantics.items():
            for field, terms in field_expectations.items():
                for term in terms:
                    self.assertIn(term, cases[number][field])

    def test_examples_reject_unknown_field(self) -> None:
        content = (SKILL_DIR / "references" / "examples.md").read_text(
            encoding="utf-8"
        )
        mutated_content = content.replace(
            "- **输入**：给已有订单列表增加按订单号搜索。",
            "- **输入**：给已有订单列表增加按订单号搜索。\n- **备注：**只用于反向验证。",
            1,
        )

        self.assertNotEqual(mutated_content, content)
        with self.assertRaises(AssertionError):
            validate_examples(mutated_content)

    def test_examples_allow_reworded_title_description(self) -> None:
        content = (SKILL_DIR / "references" / "examples.md").read_text(
            encoding="utf-8"
        )
        mutated_content = content.replace(
            "## 案例 1：一句话小型搜索",
            "## 案例 1：改写后的小型搜索标题",
            1,
        )

        self.assertNotEqual(mutated_content, content)
        validate_examples(mutated_content)

    def test_output_templates_rejects_cross_branch_second_block(self) -> None:
        content = (SKILL_DIR / "references" / "output-templates.md").read_text(
            encoding="utf-8"
        )
        mutated_content = content.replace(
            "## 补充信息后通过模板",
            "```md\n## 不通过原因\n\n- [来自其他分支的标题]\n```\n\n## 补充信息后通过模板",
            1,
        )

        self.assertNotEqual(mutated_content, content)
        with self.assertRaises(AssertionError):
            validate_output_templates(mutated_content)

    def test_output_templates_rejects_duplicate_outer_section(self) -> None:
        content = (SKILL_DIR / "references" / "output-templates.md").read_text(
            encoding="utf-8"
        )
        mutated_content = (
            content
            + "\n\n## 通过模板\n\n```md\n## 后续分析重点\n\n"
            + "- [重复分支内容]\n```\n"
        )

        with self.assertRaises(AssertionError):
            validate_output_templates(mutated_content)

    def test_question_playbook_rejects_mutated_priority_order(self) -> None:
        content = (SKILL_DIR / "references" / "question-playbook.md").read_text(
            encoding="utf-8"
        )
        mutated_content = (
            content.replace("**结论影响**", "**temporary-label**", 1)
            .replace("**核心范围**", "**结论影响**", 1)
            .replace("**temporary-label**", "**核心范围**", 1)
        )

        self.assertNotEqual(mutated_content, content)
        with self.assertRaises(AssertionError):
            validate_question_priority(mutated_content)
