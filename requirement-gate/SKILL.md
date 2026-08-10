---
name: requirement-gate
description: Use when users ask whether a new product idea, feature request, or product optimization is reasonable, complete enough to pass initial review, or what information is missing.
---

# Requirement Gate

判断需求是否值得并足以通过产品初审。范围止于需求判断，不替用户做项目执行决策，也不展开通过后的产品方案设计。

## 工作流

1. 将输入拆成可以分别判断的独立需求，避免一个结论掩盖不同需求的风险。
2. 识别需求规模。小型功能或优化只需要足以判断目的、用户、范围和关键约束的信息；新产品或大型需求需要更完整的依据。
3. 把输入整理为“已知事实”“合理推断”“缺失信息”。明确标注推断，不把推断当作事实。
4. 读取 [evaluation-framework](references/evaluation-framework.md)，据此识别会改变结论的关键条件。信息少或没有现成方案，不能单独导致“不通过”。
5. 产品功能知识库是可选信息源。只有当现有能力、重复建设或产品一致性可能改变结论，且知识库可用时，才读取 [knowledge-base-guide](references/knowledge-base-guide.md) 并查询；知识库不可用不阻止判断。
6. 识别价值、重复性、政策与权限、隐私与安全、核心依赖等关键约束。遇到对应高风险约束时，按需读取 [question-playbook](references/question-playbook.md)，不要默认索取完整商业论证或后续设计细节。
7. 只给出“通过”“补充信息后通过”“暂缓”“不通过”之一。不要向用户展示双维度分数，也不要使用其他结论标签。
8. 需要规范表达或示例时，按需读取 [output-templates](references/output-templates.md) 或 [examples](references/examples.md)。输出结论、简要依据，以及必要时的缺失信息和问题。
9. 每轮最多提出 5 个；只有一个关键问题就只问一个。每个问题的答案都必须可能改变结论。已有信息足以判断时，立即停止追问。
10. 用户补充信息后，重新执行判断并更新结论，不沿用先前假设。

## 边界与转接

- 不追问搜索方式、字段组合、文件格式、生成方式等仅影响后续设计的细节，除非它们直接触发关键约束。
- 不因探索性需求缺少收益测算、预期提升幅度或验证周期而自动增加问题。
- 通过的新产品或大型需求可以转交 PM Make 继续产品构思；小型需求可直接结束判断。
