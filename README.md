# 前端 UI 设计

`frontend-ui-design` 是一个中文 Codex Skill，适合制作前端页面、比较交互原型、精修已有界面、评审操作流程和学习设计案例。

它从用户要完成的操作出发，结合项目已有的组件、主题和 `DESIGN.md` 设计界面。交付时会说明实际检查过的状态和仍待验证的部分。

## 安装

在能访问本仓库的环境中，将仓库克隆到个人技能目录。以下命令使用默认目录，适合首次安装。

```sh
git clone https://github.com/roadsideNobody/frontend-ui-design.git "$HOME/.codex/skills/frontend-ui-design"
```

使用自定义 `CODEX_HOME` 时，将仓库放在对应的 `skills/frontend-ui-design` 目录下。个人案例库脚本使用 Python 3.10 或更高版本，只依赖标准库。

## 试一试

| 任务 | 可以这样提问 |
| --- | --- |
| 设计 | `$frontend-ui-design 为移动端预约页实现选日期、选时段和提交预约，处理满约状态。` |
| 原型 | `$frontend-ui-design 做两版可打开的作品集首页，让我先比较再选稿。` |
| 精修 | `$frontend-ui-design 精简商品详情页的操作区，保留计价和库存逻辑。` |
| 重构 | `$frontend-ui-design 重构后台筛选区，换页和返回时保留查询条件。` |
| 评审 | `$frontend-ui-design 只检查注册失败后的恢复流程，列出复现步骤和建议。` |
| 学习 | `$frontend-ui-design 学习这个案例的滚动动效，说明适用条件和复验方法。` |

## 项目规范与个人案例

项目采用的设计决定可以写入项目的 `DESIGN.md`。个人案例、经验和偏好由本地脚本单独管理，默认保存在 `$CODEX_HOME/data/frontend-ui-design`。未设置 `CODEX_HOME` 时使用 `~/.codex/data/frontend-ui-design`。

在仓库根目录执行以下命令，可以按主题检索记录。第二条命令也会返回候选和已归档的记录。

```sh
python scripts/memory.py find 动效
python scripts/memory.py find 动效 --status all
```

## 文件导航

- [SKILL.md](SKILL.md) 说明工作方式和不同任务的交付范围。
- [视觉判断](references/foundations.md) 和 [场景策略](references/scenarios.md) 帮助选择视觉重点和交互方式。
- [制作与选稿](references/workflows.md) 和 [评审与验证](references/review.md) 说明如何制作样稿、验证主流程和异常状态。
- [项目规范](references/project.md) 提供保存设计决定的方法，配有 [DESIGN.md 模板](assets/DESIGN.md)。
- [学习与存储](references/learning.md) 说明如何使用 [个人案例库脚本](scripts/memory.py)。
- [资源准入](references/resources.md) 说明外部参考与素材的使用范围。
