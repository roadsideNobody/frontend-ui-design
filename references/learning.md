# 学习、分层与检索

## 从事实提炼方法

按 L5 深度回答五个问题。看到了什么？为什么可能有效？哪些证据能支持？换一个场景需要什么条件？如何复验、何时失效？从指定维度取材，例如只学排版就看字号、行长、混排和对齐。把可观察事实与动机推断分开，静态画面无法证明点击结果。按任务积累，不安排定期自主学习。

| 来源 | 应当保留的信息 |
|---|---|
| 用户指定 | 案例、限定维度、要求记住的内容和作用范围 |
| 正向反馈 | 原话与对象。“这页不错”只说明这一次 |
| 负向反馈 | 引发不适的条件、影响及替代做法 |
| 项目复盘 | 采纳理由、操作结果和可迁移部分 |
| 方案比较 | 相同条件、不同假设、选择与舍弃理由 |
| 自我纠错 | 可复现问题、修正动作与复验，未复验留候选 |
| 外部案例 | 来源、可见事实、推断与许可，截图留存须获准 |
| 跨行业迁移 | 共同任务、前提差异、反例与新场景复查 |

例如酒店改期时保留有效房型，迁移到按日变化的服务目录时，只保留新日期仍可售的服务。重新核对选择和价格，向用户解释失效项并给出重选入口。记录决定的条件，不复制私有数据或某个页面的固定高度。

## 存到哪里

- 基础判断随 Skill 更新。项目采纳的具体决定按 [项目规范](project.md) 保存。客户身份、非公开产品、个人数据和内部资源留在获准范围。只读任务不自动积累。
- 全局个人库放脱敏后的案例 case、经验 experience、失败教训 failure、个人偏好 preference。resource 是单独检索的来源核验记录。用户明确要求记住就按其指定范围保存。明确的长期喜好用 preference + explicit，限定产品类型。记住某个推断时可直接保存 candidate，保留不确定性。
- 实践验证通过才能设 verified，写清验证环境与结果。推测和外部启发用 candidate；失去依据设 review；被替代设 archived。检索命中次数不能提升级别。整理、合并证据和归档可保留版本，永久删除前必须单独取得用户确认。脚本不提供删除入口。
- 遇到冲突先看本次明确要求、适用产品与场景，再比较表达是否明确以及时间。优先更具体的适用决定。矛盾仍影响操作才问。可共存的不同条件保留为不同记录。

## 本地执行

用 Python 3.10+ 标准库及 [memory.py](../scripts/memory.py)。以下命令从 Skill 目录运行，亦可用脚本绝对路径。默认库位于 `$CODEX_HOME/data/frontend-ui-design`，未设置 CODEX_HOME 时用 `~/.codex/data/frontend-ui-design`。可用环境变量 `FRONTEND_UI_HOME` 或在子命令前加 `--root <目录>` 隔离。测试只用临时库。

```text
python scripts/memory.py find 预约
python scripts/memory.py find 后台 --kind preference
python scripts/memory.py find 日期 --status all --limit 12
python scripts/memory.py find R07 --kind resource --status all
python scripts/memory.py get booking-date
python scripts/memory.py save record.json --expect 0
python scripts/memory.py save patch.json --expect 1
python scripts/memory.py archive booking-date --expect 2
python scripts/memory.py get booking-date --revision 1
python scripts/memory.py rebuild
```

1. 查询词在元数据内同时匹配，先以产品或动作查摘要，过窄就减词，命中后 get 读取分析。默认返回 verified 和 explicit，排除跳过的来源。用 --status all 检查候选、冲突和归档。无匹配回到基础判断。
2. 写前按来源、主题和条件查重。相同结论补充证据，矛盾或适用条件不同则另存。新建用稳定的小写英文、数字和连字符 id，期望版本为 0。将以下结构换成本次内容，写入临时 UTF-8 JSON 文件或用 save - 从标准输入传入，避免把个人数据留在项目目录。
3. 更新只传 id 与要改的字段，--expect 使用刚读取的 revision。数组与嵌套对象整体替换，合并时保留原有来源与证据。冲突后重读再合并。归档后可用明确的状态修订恢复。若结论改变，重新判断状态、证据和来源。
4. 每次修订在 records/编号/八位版本号/ 内包含 analysis.md 和 metadata.json。获准保存的配图可放在 records/编号/visuals/ 并在正文注明库内相对路径、来源与许可。索引故障时 find 回退到元数据。出现 issues 或 index_warning 时区分正文已存与索引未更新，核对损坏条目再 rebuild。重建失败保留旧索引。迁移时复制获准的原始记录，重建后核对数量、查询和归档状态。
5. 保存后用 get 核对范围、版本与内容。Python、权限或存储不可用时继续可做的分析，提供可保存内容并如实说明未保存。

示例仅说明结构，请勿写入用户库。

```json
{
  "id": "booking-date",
  "kind": "experience",
  "status": "candidate",
  "summary": "换日时只保留新日期仍有效的服务",
  "tags": ["预约", "移动端", "日期"],
  "source": {"type": "comparison", "reference": "改期流程对照"},
  "applies_if": ["可以重新核对服务有效性"],
  "exceptions": ["按日期销售的服务需重新选择"],
  "evidence": [],
  "analysis": "## 观察\n重复填写打断日期比较。\n## 待验\n切换到满约日再返回，核对服务、时段与价格。"
}
```

偏好的来源填写 `{"type":"user","reference":"用户明确要求的偏好与场景"}`。更新示例为 `{"id":"booking-date","status":"review"}`。资源使用相同公共字段，外加以下 resource 对象。逐项替换为核验事实，未查清时记 skip。decision 可为 observe、adopt、skip，adopt 还须在 evidence 记录许可和适配证据。脚本只校验填报条件，使用前仍需按 [准入规则](resources.md) 核对原始依据。

```json
{"category":"R07","checked":"2026-12-16","use":"改编组件","license":"许可待核实","credit":"待核实","fit":"尚未确认版本","decision":"skip","free":false,"accessible":false,"allowed":false,"compatible":false}
```
