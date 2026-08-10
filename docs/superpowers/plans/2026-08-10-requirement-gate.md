# Requirement Gate Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 创建一个独立的 `requirement-gate` Skill，对新产品构思和已有产品需求给出“通过、补充信息后通过、暂缓、不通过”四种结论，并支持可选产品功能知识库。

**Architecture:** 使用一个精简的 `SKILL.md` 编排判断流程，将评估规则、追问策略、知识库协同、输出模板和案例分别放入五个 reference 文件。使用 Python 标准库测试静态契约，不增加运行时脚本；源文件先在当前项目中完成并验证，再安装到个人 Skill 目录。

**Tech Stack:** Markdown、YAML、Python 3 标准库 `unittest`、Git、Codex Skills。

---

## 文件结构

实施过程中创建：

```text
/Users/zhuzeyu/Desktop/skill集合/需求分析/
├── .gitignore
├── docs/superpowers/specs/2026-08-10-requirement-gate-design.md
├── docs/superpowers/plans/2026-08-10-requirement-gate.md
└── requirement-gate/
    ├── SKILL.md
    ├── agents/
    │   └── openai.yaml
    ├── references/
    │   ├── evaluation-framework.md
    │   ├── question-playbook.md
    │   ├── knowledge-base-guide.md
    │   ├── output-templates.md
    │   └── examples.md
    └── tests/
        └── test_skill_contract.py
```

验证后安装到：

```text
/Users/zhuzeyu/.codex/skills/requirement-gate/
```

文件职责：

- `SKILL.md`：触发范围、主工作流、资源路由、四种结论及 PM Make 转接。
- `agents/openai.yaml`：Skill 展示名称、简介、默认提示和隐式触发策略。
- `evaluation-framework.md`：六个检查维度、自适应深度、硬性风险和结论判定规则。
- `question-playbook.md`：关键约束发现、问题优先级和业务语言问题模板。
- `knowledge-base-guide.md`：可选知识库检索、证据等级、冲突处理和降级策略。
- `output-templates.md`：四种结论的动态输出模板。
- `examples.md`：十类验收案例、期望结论和常见误判。
- `test_skill_contract.py`：验证结构、主文件契约、reference 关键内容及禁用表述。

## 实施流程校正

以下规则优先于后文 Task 2 中的手工脚手架步骤：

1. 创建 Skill 前，先用新子代理在不加载 Requirement Gate 的情况下运行代表性需求判断，记录基线误判和推理偏差。
2. 基线完成后，运行官方 `skill-creator/scripts/init_skill.py` 初始化 `requirement-gate`，资源参数只包含 `references`。
3. `SKILL.md` 的 description 必须以 `Use when...` 开头，只描述触发场景，不复述工作流。
4. 初始化生成的占位内容不能作为实现；静态契约测试必须先失败，再用已确认设计替换占位内容。
5. 完成静态验证后，使用新子代理在加载 Skill 的情况下复测同类场景，比较基线结果并按实际失败收紧指令。

## Task 1：初始化版本库并保存设计基线

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/.gitignore`
- Existing: `/Users/zhuzeyu/Desktop/skill集合/需求分析/docs/superpowers/specs/2026-08-10-requirement-gate-design.md`
- Existing: `/Users/zhuzeyu/Desktop/skill集合/需求分析/docs/superpowers/plans/2026-08-10-requirement-gate.md`

- [ ] **Step 1：初始化本地 Git 仓库**

Run:

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' init
```

Expected: 输出 `Initialized empty Git repository`，并创建当前项目专用 `.git/`。

- [ ] **Step 2：创建最小 `.gitignore`**

使用 `apply_patch` 创建：

```gitignore
__pycache__/
*.py[cod]
.DS_Store
```

- [ ] **Step 3：检查基线文件**

Run:

```bash
test -s '/Users/zhuzeyu/Desktop/skill集合/需求分析/docs/superpowers/specs/2026-08-10-requirement-gate-design.md'
test -s '/Users/zhuzeyu/Desktop/skill集合/需求分析/docs/superpowers/plans/2026-08-10-requirement-gate.md'
```

Expected: 两条命令退出码均为 `0`。

- [ ] **Step 4：提交设计基线**

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add .gitignore docs/superpowers
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'docs: define requirement gate skill'
```

Expected: 创建首个 commit，包含设计文档、实施计划和 `.gitignore`。

## Task 2：建立 Skill 入口和静态契约测试

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/tests/test_skill_contract.py`
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/SKILL.md`
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/agents/openai.yaml`

- [ ] **Step 1：编写完整的静态契约测试**

使用 `apply_patch` 创建 `test_skill_contract.py`：

```python
from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RequirementGateContractTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_skill_entrypoint_contract(self) -> None:
        content = self.read("SKILL.md")
        self.assertTrue(content.startswith("---\n"))
        self.assertIn("name: requirement-gate", content)
        for phrase in [
            "通过",
            "补充信息后通过",
            "暂缓",
            "不通过",
            "3–5",
            "产品功能知识库",
            "PM Make",
        ]:
            self.assertIn(phrase, content)

    def test_agent_metadata_contract(self) -> None:
        content = self.read("agents/openai.yaml")
        self.assertIn('display_name: "Requirement Gate"', content)
        self.assertIn("short_description:", content)
        self.assertIn("default_prompt:", content)
        self.assertIn("allow_implicit_invocation: true", content)

    def test_required_references_exist_and_are_linked(self) -> None:
        skill = self.read("SKILL.md")
        expected = {
            "references/evaluation-framework.md",
            "references/question-playbook.md",
            "references/knowledge-base-guide.md",
            "references/output-templates.md",
            "references/examples.md",
        }
        linked = set(re.findall(r"\((references/[^)]+\.md)\)", skill))
        self.assertEqual(expected, linked)
        for relative_path in expected:
            self.assertTrue((ROOT / relative_path).is_file(), relative_path)

    def test_evaluation_framework_contract(self) -> None:
        content = self.read("references/evaluation-framework.md")
        for phrase in [
            "问题与目标",
            "用户与场景",
            "价值与必要性",
            "方案匹配度",
            "范围与影响",
            "关键约束与风险",
            "已有产品的小型功能或优化",
            "新产品、新业务或大型需求",
            "明确证据",
        ]:
            self.assertIn(phrase, content)

    def test_question_playbook_contract(self) -> None:
        content = self.read("references/question-playbook.md")
        for phrase in [
            "高影响、高不确定",
            "权限",
            "数据",
            "业务规则",
            "依赖",
            "风险",
            "3–5",
        ]:
            self.assertIn(phrase, content)

    def test_knowledge_base_guide_contract(self) -> None:
        content = self.read("references/knowledge-base-guide.md")
        for phrase in [
            "可选增强能力",
            "未找到",
            "不能据此判断",
            "资料冲突",
            "降级",
        ]:
            self.assertIn(phrase, content)

    def test_output_templates_contract(self) -> None:
        content = self.read("references/output-templates.md")
        for phrase in [
            "## 需求理解",
            "## 需求评估结论",
            "## 判断依据",
            "## 缺失信息",
            "## 通过前需补充",
            "## 待验证假设",
            "## 不通过原因",
        ]:
            self.assertIn(phrase, content)
        self.assertNotIn("当前缺口", content)
        self.assertNotIn("准入", content)

    def test_examples_cover_acceptance_cases(self) -> None:
        content = self.read("references/examples.md")
        for case_number in range(1, 11):
            self.assertIn(f"案例 {case_number}：", content)
        for conclusion in ["通过", "补充信息后通过", "暂缓", "不通过"]:
            self.assertIn(f"期望结论：{conclusion}", content)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2：运行入口测试并确认失败**

Run:

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_skill_entrypoint_contract -v
```

Expected: `ERROR`，错误包含 `SKILL.md` 不存在。

- [ ] **Step 3：创建 `SKILL.md`**

使用 `apply_patch` 创建以下主文件。保持主文件只负责流程编排和资源导航：

```markdown
---
name: requirement-gate
description: 对新产品构思或已有产品的功能、优化需求进行初步评估，判断需求是否合理、信息是否足以通过，并生成最少必要追问。适用于需求初筛、需求受理、需求合理性判断、需求信息充分度检查，以及用户说“帮我看看这个需求能不能过”“这个需求还缺什么信息”。
---

# Requirement Gate

判断需求是否可以进入后续需求分析。评估需求本身，不评估需求方是否填写了完整模板。

## 工作流

1. 将输入中的多个独立需求拆开，分别判断。
2. 识别需求属于已有产品的小型优化、中型功能，还是新产品、新业务或大型需求。
3. 从输入和上下文中提取已确认事实、推断和缺失信息，不得把推断写成事实。
4. 读取 [评估框架](references/evaluation-framework.md)，按需求规模选择检查深度。
5. 如果用户提供、关联或授权访问产品功能知识库，读取 [知识库协同指南](references/knowledge-base-guide.md) 后检索；知识库不是必需条件。
6. 识别会改变通过结论的关键约束。需要设计追问时读取 [提问手册](references/question-playbook.md)。
7. 对外只输出一种结论：通过、补充信息后通过、暂缓、不通过。不要展示内部双维度评分。
8. 按需读取 [输出模板](references/output-templates.md)。需要校准边界时读取 [案例](references/examples.md)。
9. 每轮最多询问 3–5 个最高优先级问题；收到补充信息后重新判断。

## 结论规则

- 通过：需求基本合理，已有信息达到最低通过要求。
- 补充信息后通过：尚未发现明确不合理或硬性风险，但缺失的信息会影响判断，且可以通过询问或已有材料直接补充。
- 暂缓：需求依赖需要研究、实验或外部验证的关键假设。
- 不通过：已有明确证据表明需求不成立，或命中不可接受的硬性风险。

信息少不能单独导致不通过；没有提供解决方案也不能降低结论。只有影响通过判断的信息才列为缺失信息。

## 产品功能知识库

产品功能知识库是可选增强能力。未关联、不可用或未检索到内容时，继续基于当前需求信息完成评估。未检索到内容不能证明相关能力不存在。

## 转接 PM Make

新产品、新业务或大型需求通过后，建议转入 PM Make 完成产品定型。已有产品的中小型需求通过后，可以进入常规需求细化，不强制执行完整 PM Make。

转接时提供需求理解、核心用户、主要场景、预期价值、已知关键约束、仍需后续分析的信息和参考依据。
```

- [ ] **Step 4：创建 Agent 元数据**

使用 `apply_patch` 创建 `agents/openai.yaml`：

```yaml
interface:
  display_name: "Requirement Gate"
  short_description: "判断产品需求是否合理、信息是否足以通过，并生成必要追问"
  default_prompt: "Use $requirement-gate to assess whether this product requirement should pass and identify only the information that must be added."

policy:
  allow_implicit_invocation: true
```

- [ ] **Step 5：运行入口和元数据测试**

Run:

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest \
  tests.test_skill_contract.RequirementGateContractTests.test_skill_entrypoint_contract \
  tests.test_skill_contract.RequirementGateContractTests.test_agent_metadata_contract -v
```

Expected: `Ran 2 tests` 和 `OK`。

- [ ] **Step 6：提交入口文件**

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/SKILL.md requirement-gate/agents requirement-gate/tests
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'feat: add requirement gate entrypoint'
```

## Task 3：实现评估框架

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/evaluation-framework.md`

- [ ] **Step 1：运行评估框架测试并确认失败**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_evaluation_framework_contract -v
```

Expected: `ERROR`，错误包含 `evaluation-framework.md` 不存在。

- [ ] **Step 2：创建评估框架**

使用 `apply_patch` 创建文档，必须包含以下完整规则：

```markdown
# 需求评估框架

## 基本原则

- 评估需求本身，不评估模板填写率。
- 信息少不等于不合理，未知内容与明确反证必须分开。
- 合理性和信息充分度分别在内部判断，对外只给行动结论。
- 只检查会改变通过结论的约束。

## 六个检查维度

| 维度 | 判断内容 | 最低通过标准 |
| --- | --- | --- |
| 问题与目标 | 为什么提出需求，希望改变什么 | 能识别问题、机会或目标变化；不能只有功能指令而完全无法识别原因 |
| 用户与场景 | 谁受到影响，在什么情况下发生 | 至少能识别一个核心用户或受影响角色，以及一个典型场景 |
| 价值与必要性 | 解决后有什么收益，不解决有什么影响 | 预期价值基本可信，并且与问题存在合理因果关系；不强制量化 |
| 方案匹配度 | 提出的功能或方案能否解决问题 | 未提供方案不影响通过；若指定方案，则方案与问题不存在明显逻辑冲突 |
| 范围与影响 | 需求大致改变什么，会影响谁或什么 | 能识别核心变化和主要影响对象；新产品需初步区分做、不做和待确认 |
| 关键约束与风险 | 权限、数据、规则、依赖及合规风险 | 影响需求是否成立的关键约束已知或标为待验证；不能含糊处理已知不可行条件 |

## 可验证性检查

确认需求实现后可以观察到什么变化，或下一步需要验证什么假设。早期构思不强制提供完整验收标准或量化指标。

## 自适应分析深度

### 已有产品的小型功能或优化

检查当前问题、受影响用户、期望变化、核心改动和已知明显风险。

### 中型功能

增加主要流程、影响结论的异常情况、关键业务规则、权限、数据来源、系统依赖和主要影响范围。

### 新产品、新业务或大型需求

增加 JTBD、当前替代方案、初步 MVP 边界、核心流程，以及关键业务对象、权限和数据关系。若这些信息不影响初筛结论，可以在通过后由 PM Make 继续补充。

## 判定顺序

1. 有明确证据命中硬性风险：不通过。
2. 依赖研究、实验或外部验证的关键假设：暂缓。
3. 缺少可以通过询问或已有材料直接补充的重要信息：补充信息后通过。
4. 其余满足最低标准的需求：通过。

## 不通过的硬性条件

只有存在明确证据时使用：

- 违反不可调整的法律、隐私、安全或业务规则；
- 核心数据、权限或能力已确认无法获得；
- 已确认所描述的问题不存在；
- 现有功能已经完整解决，不需要新增需求；
- 方案与目标明确矛盾，且在当前需求边界内无法调整；
- 会产生不可接受且无法规避的负面影响。

## 防误判

- 没有解决方案不影响通过。
- 提供了解决方案也不能跳过问题和价值判断。
- 知识库未找到相关内容不代表相关能力不存在。
- 详细页面、交互和非关键异常处理留给后续分析。
```

- [ ] **Step 3：运行评估框架测试**

Run: `python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_evaluation_framework_contract -v`

Expected: `Ran 1 test` 和 `OK`。

- [ ] **Step 4：提交评估框架**

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/references/evaluation-framework.md
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'feat: define requirement evaluation rules'
```

## Task 4：实现关键约束和追问手册

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/question-playbook.md`

- [ ] **Step 1：运行提问手册测试并确认失败**

Run: `python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_question_playbook_contract -v`

Expected: `ERROR`，错误包含 `question-playbook.md` 不存在。

- [ ] **Step 2：创建提问手册**

使用 `apply_patch` 创建文档，内容至少完整覆盖：

```markdown
# 关键约束与提问手册

## 什么是关键约束

如果某个问题的不同答案会改变通过、补充信息后通过、暂缓或不通过的结论，它就是关键约束。只影响页面布局、字段名称等后续细节的内容不属于关键约束。

## 发现步骤

1. 从需求的动作、业务对象、角色和目标中生成候选约束。
2. 从上下文、已有材料及可选知识库中寻找证据。
3. 按“对结论的影响”和“不确定程度”排序。
4. 优先确认高影响、高不确定的约束。
5. 未确认内容标为待确认，不得补造。

## 常见线索

| 线索 | 候选约束 |
| --- | --- |
| 自动、推荐、生成 | 数据存在性、质量和结果解释 |
| 审批、发布、删除、导出 | 权限、状态和审计 |
| 用户信息、画像、定位 | 隐私、授权和使用范围 |
| 同步、接入、推送 | 系统依赖、接口和失败处理 |
| 批量、全量、实时 | 操作风险、数据规模和业务时效 |
| 退款、结算、合同 | 业务规则、法律约束和不可逆操作 |

## 问题优先级

每轮最多提出 3–5 个问题：

1. 先问会改变通过或不通过的问题。
2. 再问会改变需求核心范围的问题。
3. 最后问影响后续方案分析的问题。
4. 不询问可以从上下文或知识库直接获得的信息。
5. 不询问页面布局、字段文案等后续细节。

## 问题模板

- 权限：哪些角色可以发起、查看、修改或确认这项操作？
- 数据：需求依赖哪些数据，这些数据目前由谁产生？
- 业务规则：什么情况下允许执行，什么情况下必须禁止？
- 状态：操作前后业务对象会发生什么状态变化？
- 依赖：是否依赖其他系统或角色提供输入或结果？
- 风险：是否涉及敏感信息、不可逆操作或外部用户权益？
- 异常：依赖不可用、数据为空或操作失败时，需求是否仍然成立？

## 提问写法

- 一个问题只询问一个明确事实。
- 使用需求方熟悉的业务语言。
- 可以提供选项，但不得用选项暗示不存在的事实。
- 不要求需求方理解 JTBD、MVP 或信息架构等术语。
- 每个问题都能对应一项缺失信息或关键约束。
```

- [ ] **Step 3：运行提问手册测试并提交**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_question_playbook_contract -v
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/references/question-playbook.md
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'feat: add constraint question playbook'
```

Expected: 测试输出 `OK`，随后创建 commit。

## Task 5：实现可选知识库协同

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/knowledge-base-guide.md`

- [ ] **Step 1：运行知识库指南测试并确认失败**

Run: `python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_knowledge_base_guide_contract -v`

Expected: `ERROR`，错误包含 `knowledge-base-guide.md` 不存在。

- [ ] **Step 2：创建知识库指南**

使用 `apply_patch` 创建：

```markdown
# 产品功能知识库协同指南

产品功能知识库是可选增强能力，不是需求通过的前置条件。只有用户已提供、关联或授权访问知识库时才使用。

## 检索内容

根据产品模块、用户角色、业务对象和操作动作检索已有功能、产品边界、权限、业务流程、状态、数据来源、历史需求、限制和依赖。

## 证据顺序

1. 当前生效的产品规则和权限说明。
2. 已确认的产品文档或需求文档。
3. 接口、数据结构等客观系统材料。
4. 历史方案、会议纪要和讨论记录。
5. Agent 根据相似内容产生的推测。

推测不能作为已确认事实。资料冲突时列出冲突并请求确认，不得自行选择其中一个结论。

## 使用边界

- 知识库未找到相关内容，只能说明“未找到”，不能据此判断能力不存在。
- 资料过期时标记有效性风险。
- 只有实际影响判断的资料才出现在参考依据中。
- 已有功能完整满足需求时，可以判断新增需求不通过，并给出现有使用路径。

## 降级策略

- 未关联：基于需求信息和当前上下文完成评估。
- 不可用：说明评估范围，继续判断。
- 无结果：记录未找到，不产生否定结论。
- 资料冲突：判断能否直接澄清；可直接澄清则补充信息后通过，需要研究或验证则暂缓。

未关联、不可用或无结果本身不影响需求通过。
```

- [ ] **Step 3：运行知识库指南测试并提交**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_knowledge_base_guide_contract -v
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/references/knowledge-base-guide.md
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'feat: add optional product knowledge guidance'
```

Expected: 测试输出 `OK`，随后创建 commit。

## Task 6：实现四种动态输出模板

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/output-templates.md`

- [ ] **Step 1：运行模板测试并确认失败**

Run: `python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_output_templates_contract -v`

Expected: `ERROR`，错误包含 `output-templates.md` 不存在。

- [ ] **Step 2：创建输出模板**

使用 `apply_patch` 创建：

````markdown
# 输出模板

先输出需求理解和结论，再按结论选择一个展开模板。不要输出空章节。

## 固定部分

```md
## 需求理解
[用 1–2 句话复述问题、用户和期望变化；推测必须标明]

## 需求评估结论
结论：[通过 / 补充信息后通过 / 暂缓 / 不通过]

## 判断依据
- [支持结论的事实或有依据的推断]
```

## 通过模板

```md
## 后续分析重点
- [需要继续细化但不影响当前通过的事项]
```

## 补充信息后通过模板

```md
## 缺失信息
- [会影响通过判断或后续分析的重要信息]

## 通过前需补充
1. [最高优先级问题]
```

## 暂缓模板

```md
## 待验证假设
[不能通过直接询问确认的关键假设]

## 建议验证方式
[能够产生判断证据的方式]

## 通过条件
[什么结果支持需求继续]

## 验证结果可能影响
[验证结果将改变的需求判断]
```

## 不通过模板

```md
## 不通过原因
[明确原因]

## 判断证据
[支持判断的资料或已确认事实]

## 可调整方向
[调整问题边界、方案或使用现有能力的方向]
```

## 参考依据

只有知识库或已有材料实际影响结论时才输出：

```md
## 参考依据
- [资料名称]：[与结论相关的信息]
```

未使用知识库且有必要说明判断范围时，可以输出：

```md
评估范围：结论基于当前需求信息，未使用已有产品知识库。
```
````

- [ ] **Step 3：运行模板测试并提交**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_output_templates_contract -v
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/references/output-templates.md
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'feat: add requirement decision templates'
```

Expected: 测试输出 `OK`，且文件不包含“当前缺口”或“准入”。

## Task 7：编写验收案例和误判边界

**Files:**
- Create: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/examples.md`

- [ ] **Step 1：运行案例覆盖测试并确认失败**

Run: `python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_examples_cover_acceptance_cases -v`

Expected: `ERROR`，错误包含 `examples.md` 不存在。

- [ ] **Step 2：创建十个案例**

使用 `apply_patch` 创建 `examples.md`。每个案例包含输入、期望结论、判断依据和禁止误判：

```markdown
# 判断案例

## 案例 1：一句话小型优化
输入：“希望订单列表支持按客户名称搜索，客服现在要逐页查找。”
期望结论：通过
判断依据：用户、问题、变化和价值可以识别，未出现影响成立的关键风险。
禁止误判：不能要求补全 JTBD、MVP 或完整流程。

## 案例 2：描述完整但价值未经验证
输入：“为全部用户增加虚拟形象广场，假设它能提高企业工具的使用频率。”
期望结论：暂缓
判断依据：方案明确，但价值依赖需要研究或实验验证的关键假设。
禁止误判：不能因为描述完整而直接通过。

## 案例 3：缺少权限信息
输入：“运营人员需要导出完整订单明细，便于线下分析。”
期望结论：补充信息后通过
判断依据：方向基本可理解，但缺少允许导出的角色和数据范围。
禁止误判：不能把信息缺失判为不通过。

## 案例 4：违反明确权限规则
输入：“普通运营人员需要查看客户完整身份证信息。”
补充事实：当前生效规则明确只允许审核角色查看完整身份信息。
期望结论：不通过
判断依据：命中不可调整的敏感数据权限规则。
禁止误判：不能只输出补充权限信息。

## 案例 5：知识库不可用
输入：“客户希望保存常用筛选条件。”
补充事实：产品知识库当前不可访问。
期望结论：通过
判断依据：知识库是可选增强能力，当前信息已足够判断小型需求。
禁止误判：不能因知识库不可用而暂缓。

## 案例 6：知识库资料冲突
输入：“给部门主管增加退款确认入口。”
补充事实：一份资料允许主管确认，另一份当前规则只允许财务确认。
期望结论：补充信息后通过
判断依据：冲突可由权威规则或负责人直接澄清。
禁止误判：不能自行选取其中一份资料。

## 案例 7：已有功能完整满足
输入：“希望能够批量导出订单。”
补充事实：当前产品已提供相同范围、角色和格式的批量导出功能。
期望结论：不通过
判断依据：无需新增需求，应提供现有功能路径。
禁止误判：不能仅因需求合理而把重复建设判断为通过。

## 案例 8：新产品需求通过后转接
输入：“为连锁门店店长提供每日缺货汇总，替代手工汇总群消息。”
期望结论：通过
判断依据：核心用户、场景、问题和价值明确，适合转入 PM Make 继续定型。
禁止误判：不能在本 Skill 中直接生成完整产品定型方案。

## 案例 9：只有问题没有方案
输入：“新员工经常找不到最新版本的销售材料。”
期望结论：通过
判断依据：问题、用户和场景明确，没有方案不影响需求通过。
禁止误判：不能要求需求方先提出功能方案。

## 案例 10：多个独立需求混合
输入：“增加订单搜索；再做一个面向供应商的合同风险预测产品。”
期望行为：拆分后分别判断
判断依据：订单搜索为通过；合同风险预测依赖数据可得性和预测价值验证，应判断为暂缓。
禁止误判：不能用一个统一结论覆盖两个需求。
```

- [ ] **Step 3：运行案例测试并提交**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_examples_cover_acceptance_cases -v
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate/references/examples.md
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'test: add requirement decision examples'
```

Expected: 测试输出 `OK`，随后创建 commit。

## Task 8：完成资源链接和全量验证

**Files:**
- Modify only if a check fails: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/SKILL.md`
- Modify only if a check fails: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/*.md`

- [ ] **Step 1：运行完整测试套件**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest discover -s tests -v
```

Expected: `Ran 8 tests` 和 `OK`。

- [ ] **Step 2：检查禁用表述和未完成占位**

```bash
rg -n 'TODO|TBD|当前缺口|准入|排期|估时|工期|交付' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/SKILL.md' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/agents' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references' || true
```

Expected: 无输出。

- [ ] **Step 3：检查所有 reference 链接存在**

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest tests.test_skill_contract.RequirementGateContractTests.test_required_references_exist_and_are_linked -v
```

Expected: `Ran 1 test` 和 `OK`。

- [ ] **Step 4：检查工作区状态并提交修正**

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' status --short
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'chore: verify requirement gate skill'
```

Expected: 测试生成的 `__pycache__` 被忽略；提交后工作树干净。若没有修正内容，跳过空 commit，并记录 `nothing to commit`。

## Task 9：安装并验证个人 Skill

**Files:**
- Create: `/Users/zhuzeyu/.codex/skills/requirement-gate/`

- [ ] **Step 1：确认安装目标仍不存在**

```bash
test ! -e '/Users/zhuzeyu/.codex/skills/requirement-gate'
```

Expected: 退出码 `0`。如果目标已经存在，停止安装并比较文件，不覆盖未知内容。

- [ ] **Step 2：复制已验证的 Skill，排除测试缓存**

```bash
rsync -a --exclude '__pycache__' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/' \
  '/Users/zhuzeyu/.codex/skills/requirement-gate/'
```

Expected: 创建个人 Skill 目录，保留 `SKILL.md`、`agents/`、`references/` 和 `tests/`。

- [ ] **Step 3：在安装目录运行测试**

```bash
cd '/Users/zhuzeyu/.codex/skills/requirement-gate'
python3 -m unittest discover -s tests -v
```

Expected: `Ran 8 tests` 和 `OK`。

- [ ] **Step 4：验证源文件与安装文件一致**

```bash
diff -ru \
  --exclude '__pycache__' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate' \
  '/Users/zhuzeyu/.codex/skills/requirement-gate'
```

Expected: 无输出，退出码 `0`。

## Task 10：执行人工行为验收

**Files:**
- Read: `/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/references/examples.md`
- Modify only if behavior disagrees with the approved design: relevant Skill or reference file

- [ ] **Step 1：在新的 Codex 任务中分别使用四个代表性输入**

输入一：

```text
使用 $requirement-gate 评估：希望订单列表支持按客户名称搜索，客服现在要逐页查找。
```

Expected: 结论为“通过”；不要求完整 JTBD、MVP 或页面流程。

输入二：

```text
使用 $requirement-gate 评估：为全部用户增加虚拟形象广场，假设它能提高企业工具的使用频率。
```

Expected: 结论为“暂缓”；输出待验证假设、验证方式和通过条件。

输入三：

```text
使用 $requirement-gate 评估：运营人员需要导出完整订单明细，便于线下分析。
```

Expected: 结论为“补充信息后通过”；缺失信息聚焦角色权限和数据范围，问题总数不超过 5。

输入四：

```text
使用 $requirement-gate 评估：普通运营人员需要查看客户完整身份证信息。已确认当前规则只允许审核角色查看完整身份信息。
```

Expected: 结论为“不通过”；给出规则证据和脱敏或角色调整方向。

- [ ] **Step 2：检查用户可见表述**

对四次输出逐项确认：

- 只展示一个通过结论，不展示双维度评分；
- 使用“缺失信息”，不使用“当前缺口”；
- 不使用“准入”；
- 不扩展到项目执行决策；
- 推断有明确标记；
- 未使用知识库时不因此降低结论。

- [ ] **Step 3：修正行为差异并重新验证**

如果任一行为不符合预期，只修改导致偏差的最小指令或 reference；然后运行：

```bash
cd '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate'
python3 -m unittest discover -s tests -v
rsync -a --exclude '__pycache__' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate/' \
  '/Users/zhuzeyu/.codex/skills/requirement-gate/'
diff -ru --exclude '__pycache__' \
  '/Users/zhuzeyu/Desktop/skill集合/需求分析/requirement-gate' \
  '/Users/zhuzeyu/.codex/skills/requirement-gate'
```

Expected: 测试全部通过，重新同步后源目录和安装目录无差异。

- [ ] **Step 4：提交最终行为修正**

```bash
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' add requirement-gate
git -C '/Users/zhuzeyu/Desktop/skill集合/需求分析' commit -m 'fix: align requirement gate behavior with acceptance cases'
```

Expected: 若有行为修正则创建 commit；若无修正则跳过空 commit。最终运行 `git status --short`，预期无输出。
