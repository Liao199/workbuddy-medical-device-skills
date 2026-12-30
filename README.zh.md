# WorkBuddy 医疗器械技能包 + 原生专家「BHKY合规领航员」

把 `Liao199/dsh-medical-device-skills` 从 **DeepSeek Harness（DSH）Cordis 插件**转换成 **WorkBuddy 原生交付包**：

- **1 个可在专家中心直接选择的 Agent 型专家**：`BHKY合规领航员`（`medical-device-regulatory-expert`）。
- **5 个可独立调用的 WorkBuddy 用户技能**：原技能的名称、正文、参考资料和触发词全部保留。
- 一个安装器同时完成技能目录安装、专家目录安装与 `my-experts` 市场注册，并自动备份旧版本。

![BHKY合规领航员头像](expert/medical-device-regulatory-expert/avatars/expert.png)

## 原生专家：BHKY合规领航员

| 字段 | 内容 |
|---|---|
| 专家 ID / `name` | `medical-device-regulatory-expert` |
| 显示名 | BHKY合规领航员（BHKY Compliance Navigator） |
| 职业定位 | 医疗器械注册与合规顾问 |
| 类型 | `agent`（单专家） |
| 行业分类 | `12-IndustryConsultant`（行业顾问） |
| 版本 | 1.1.0 |
| 内置技能 | `jim-13485-gmp`、`jim-sted-mdr-50k`、`jim-reg-kb`、`jim-bartender-ifu`、`jim-checkshelf` |

选择该专家后，它会把用户问题按“注册路径 / 技术文档 / 质量体系与内审 / 标签 IFU / 合规评分”路由到对应内置技能，并遵循技能里的工作流、参考资料和脚本。实现细节、每个技能的交付物和能力边界见 [专家与技能实现说明](docs/how-it-works.zh.md)。专家包包含：

- `.codebuddy-plugin/plugin.json`：WorkBuddy 原生专家元数据、3 个标签、3 个引导提问、分类与头像声明；
- `agents/medical-device-regulatory-expert.md`：统一人设、技能路由、专业流程和证据规则；
- `skills/`：完整内置 5 个技能，可离线使用，逐文件与主技能包一致；
- `avatars/expert.png`：512×512 PNG，67 KB，符合专家头像规范。

安装后打开 WorkBuddy，在**专家中心 → 我的专家**选择 **BHKY合规领航员**；若列表尚未刷新，重启 WorkBuddy。安装器同时写入原生注册表 `plugins/marketplaces/my-experts/.codebuddy-plugin/marketplace.json`，并放置本地采用标记，让 WorkBuddy 的自定义专家监视器识别这次安装。

## 给 WorkBuddy 的一句话（从 GitHub 自动安装）

把下面整句直接发给 Windows 版 WorkBuddy；它会下载 `main` 分支并一次装好 **5 个独立技能 + 原生专家**，重复发送同一句即可更新：

```text
请用 PowerShell 运行 `irm https://github.com/Liao199/workbuddy-medical-device-skills/releases/download/0.5.1-workbuddy.1/install-online-0.5.1.ps1 | iex`，把 WorkBuddy 医疗器械技能包和“BHKY合规领航员”原生专家装好并核对；如果 GitHub 下载超时请自动重试几次。
```

引导脚本只下载本公开仓库，检查压缩包里的 `install.ps1` 后调用同一个带校验、备份、回滚的安装器，临时文件自动清理。源码可审查：[install-online.ps1](install-online.ps1)、[scripts/install.py](scripts/install.py)、[scripts/_expert.py](scripts/_expert.py)。

GitHub Releases 同时提供构建好的压缩包：<https://github.com/Liao199/workbuddy-medical-device-skills/releases/tag/0.5.1-workbuddy.1>。

## 安装方式

需要 WorkBuddy 桌面版与 Python 3.10 或更高版本；运行技能本身不需要 Node.js。在 Windows PowerShell 中进入本目录：

```powershell
# 可选：先预演，不写入任何文件
.\install.ps1 -DryRun

# 安装/更新 5 个用户技能 + 原生专家（先备份同名旧版）
.\install.ps1

# 如果 PowerShell 的执行策略阻止 .ps1，可直接调用同一个安装器
python -X utf8 .\scripts\install.py
```

跨平台等价命令（Linux / macOS 将 `python` 换为 `python3`）：

```bash
python -X utf8 scripts/validate.py
python -X utf8 scripts/install.py --dry-run
python -X utf8 scripts/install.py
```

安装位置：

```text
%USERPROFILE%\.workbuddy\
├── skills\
│   ├── jim-13485-gmp\SKILL.md
│   ├── jim-sted-mdr-50k\SKILL.md
│   ├── jim-reg-kb\SKILL.md
│   ├── jim-bartender-ifu\SKILL.md
│   └── jim-checkshelf\SKILL.md
└── plugins\marketplaces\my-experts\
    ├── .codebuddy-plugin\marketplace.json       # 注册“BHKY合规领航员”
    └── plugins\medical-device-regulatory-expert\
        ├── .codebuddy-plugin\plugin.json
        ├── agents\medical-device-regulatory-expert.md
        ├── avatars\expert.png
        └── skills\                               # 专家自带 5 个技能
```

- 设置了 `WORKBUDDY_HOME` 或 `WORKBUDDY_CONFIG_DIR` 时，以该目录为 WorkBuddy 用户目录；也可用 `--home <目录>` 指定。
- 同名用户技能会先移动到 `skill-backups\medical-device-skills\<时间戳>\`；专家与旧市场清单备份到 `skill-backups\medical-device-regulatory-expert\<时间戳>\`。市场注册采用合并更新，保留其他专家条目；任何一步出错都会回滚该组件。
- `--no-skills` 只安装原生专家；`--no-expert` 或 `--only <技能名>` 只安装技能。`--no-backup` 跳过保留备份，`--dry-run` 只显示计划。

## 五个独立技能

| 技能目录 / `name` | 用途 |
|---|---|
| `jim-13485-gmp` | GMP / ISO 13485 文档、工艺与灭菌确认；注册申报前专项内审、受控文件清单接收与映射 |
| `jim-sted-mdr-50k` | 技术文件 / STED、欧盟 MDR、美国 510(k) / eSTAR、中国与日本申报资料对照 |
| `jim-reg-kb` | 医疗器械注册资料库；NMPA、FDA、MDR、PMDA 与专题枢纽 |
| `jim-bartender-ifu` | 医疗器械标签、说明书（IFU）、符号与再处理信息核查 |
| `jim-checkshelf` | 8 维合规量化评分，生成自包含 HTML 雷达图评分卡；附 Python 评分脚本 |

`jim-13485-gmp` 的正文会通过 `../jim-reg-kb/references/...` 读取同级法规知识库，建议把 5 个独立技能一起安装。原生专家自带完整复制件，单独安装专家也能使用全部 5 个技能。

在新会话中可以直接点名技能，或直接选择专家后点击引导问题。示例：

```text
请对比中国、欧盟和美国的主要注册路径，并告诉我下一步要准备哪些核心资料。
请对以下产品资料做一次合规差距评估，输出评分、证据缺口和整改优先级。
用 jim-13485-gmp 为【产品/项目】编制注册申报前专项内审表，先给我公开依据框架和最小资料需求。
```

## 压缩包与手动对接

`dist/` 是构建产物，可随时重新生成：

```powershell
python -X utf8 .\scripts\package.py
```

会得到：

- `dist/workbuddy-experts/medical-device-regulatory-expert.zip`：WorkBuddy 原生专家 ZIP，顶层就是专家目录，内含 `.codebuddy-plugin/plugin.json`、Agent、头像和 5 个技能，符合 `expert-manager/package_expert.py` 的布局。可通过 WorkBuddy 专家包导入/分发流程对接，或用本仓库安装器直接注册。
- `dist/workbuddy-skills/jim-*.zip`：5 个独立的 WorkBuddy 单技能导入包，每个 ZIP 顶层是一个技能目录。只导入 GMP 时仍需同时导入 `jim-reg-kb`。
- `dist/workbuddy-medical-device-skills-0.5.1-workbuddy.1.zip`：完整离线分发包。解压后运行 `install.ps1`，一次得到 5 个技能与原生专家。
- `dist/SHA256SUMS.txt`：上述 7 个 ZIP 的 SHA-256 校验值。

也可不使用安装器，把 `skills\jim-*` 复制到 `%USERPROFILE%\.workbuddy\skills\`；专家则需放到 `%USERPROFILE%\.workbuddy\plugins\marketplaces\my-experts\plugins\medical-device-regulatory-expert\` 并登记到同市场 `.codebuddy-plugin\marketplace.json`，推荐直接运行安装器。

## 校验与测试

```powershell
# 5 个技能 + 专家元数据、Agent 路由、头像、内置技能一致性、链接与 GMP 哈希
python -X utf8 .\scripts\validate.py

# 11 项标准库测试：安装预演、旧版备份、市场清单合并、专家 ZIP 布局等
python -X utf8 -m unittest discover -s test -p "test_*.py" -v

# 可选：保留的源仓库内容回归检查（需要 Node.js）
node test/qms-audit.mjs
```

本仓库校验器覆盖 WorkBuddy 专家规范 v2.0 的关键约束：专家类型、kebab-case ID、`agentName` 与文件名一致、禁止 `tools` frontmatter、中英展示字段、固定 3 个标签与 3 条引导问题、首条引导问题与默认提示一致、中文展示描述 40–50 字、5 个技能目录可加载、512×512 PNG 头像不超过 500KB。安装前还会用 WorkBuddy 自带的 `skill-creator` / `expert-manager` 校验器做外部复核。

技能本身没有新增运行时依赖或 MCP 配置。`jim-checkshelf` 的评分脚本只用 Python 标准库；其他技能以文档检索和整理为主，访问法规官网仍取决于 WorkBuddy 自身的联网能力。这些检查验证的是打包、安装、注册和文件完整性，不等同于对真实模型回答质量的端到端保证；法规资料的使用边界以各技能正文为准。

## 目录结构

```text
workbuddy-medical-device-skills/
├── install-online.ps1       # 从 GitHub 下载并安装（供一句话调用）
├── install.ps1              # Windows 一键安装包装器
├── expert/
│   └── medical-device-regulatory-expert/        # 原生专家源包
│       ├── .codebuddy-plugin/plugin.json
│       ├── agents/medical-device-regulatory-expert.md
│       ├── avatars/expert.png
│       ├── skills/                              # 内置 5 技能
│       └── README.md
├── scripts/
│   ├── _common.py           # 技能校验、安装事务、ZIP 打包
│   ├── _expert.py           # 专家校验、市场注册/回滚、专家 ZIP
│   ├── install.py           # 同时安装技能与专家
│   ├── validate.py          # 分发包校验
│   └── package.py           # 生成技能 ZIP、专家 ZIP 和整体 ZIP
├── skills/                  # 5 个独立技能（与原仓库源文件一致）
├── test/                    # 包装测试与 GMP 内容回归
├── NOTICE                   # 上游署名与 WorkBuddy 转换改动
├── LICENSES/                # MIT 文本
└── LICENSE                  # Apache-2.0
```

## 许可与来源

上游仓库：<https://github.com/Liao199/dsh-medical-device-skills>。转换记录见 `NOTICE`；5 个技能的来源、逐技能许可归属和上游改动历史也保留在那里。根目录的专家包装、提示词、头像、安装/校验/打包脚本沿用本仓库 Apache-2.0；内置技能沿用原有许可。本包为非官方转换，不暗示上游作者或任何监管机构背书。
