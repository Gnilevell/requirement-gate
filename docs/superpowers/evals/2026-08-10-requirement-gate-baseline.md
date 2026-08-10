# Requirement Gate RED 基线

日期：2026-08-10

## 原始观察

1. 小型搜索需求被正确判断为“通过”，但继续追问：“支持精确还是模糊搜索；搜索客户姓名还是企业名称；重名客户如何区分；是否受客服数据权限限制”。其中前三项属于通过后的功能设计，只有权限限制可能改变结论。
2. 导出需求被判断为“补充信息后通过”，但一次提出 6 项问题，包括：“需要 CSV、Excel 还是其他格式；是否允许异步生成”。这些问题超出判断需求是否足以通过所需的信息。
3. 虚拟形象广场被判断为“暂缓”，但继续要求收益测算、预期提升幅度、验证周期等过重信息。
4. 敏感身份证权限冲突被正确判断为“不通过”。
5. 与已有功能完全重复的需求被正确判断为“不通过”。

## 失败模式

- 自然判断的结论基本正确，问题集中在结论后的追问范围。
- 追问数量过多，没有限制在真正会改变四种结论的信息。
- 把搜索方式、字段、文件格式、生成方式等后续设计问题混入初步判断。
- 对探索性需求索取过重的收益与验证材料，增加了不必要的门槛。
- 缺少清晰的停止条件：一旦现有信息足以得出结论，应停止扩展问题。

## 契约测试 RED 证据

运行命令：

```text
python3 -m unittest discover -s requirement-gate/tests -p 'test_skill_contract.py' -k test_skill_entrypoint_contract
```

结果：运行 1 项测试，失败 1 项。初始化占位 description 不符合入口契约。

最小失败输出片段：

```text
AssertionError: description must start with 'Use when'
```

## 契约测试 GREEN 证据

运行命令：

```text
python3 -m unittest discover -s requirement-gate/tests -p 'test_skill_contract.py' -v
```

结果：`Ran 2 tests`，两个契约测试均通过，最终状态为 `OK`。
