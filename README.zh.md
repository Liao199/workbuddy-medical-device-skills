# WorkBuddy 医疗器械技能包

把 `Liao199/dsh-medical-device-skills` 从 **DeepSeek Harness（DSH）Cordis 插件**转换成 **WorkBuddy 原生用户技能包**。5 个技能的名称、正文、参考资料和原有触发词全部保留。

| 技能目录 / `name` | 用途 |
|---|---|
| `jim-13485-gmp` | GMP / ISO 13485 文档、工艺与灭菌确认；注册申报前专项内审、受控文件清单接收与映射 |
| `jim-sted-mdr-50k` | 技术文件 / STED、欧盟 MDR、美国 510(k) / eSTAR、中国与日本申报资料对照 |
| `jim-reg-kb` | 医疗器械注册资料库；NMPA、FDA、MDR、PMDA 及专题枢纽 |
| `jim-bartender-ifu` | 医疗器械标签、说明书（IFU）、符号与再处理信息核查 |
| `jim-checkshelf` | 8 维合规量化评分，生成自包含的 HTML 雷达图评分卡；附 Python 评分脚本 |

## 为什么这样改

- **DSH** 通过 Cordis 插件把一个 npm 包挂到 `ctx.skills`；原来的 `package.json`、`cordis.patch.yml`、`lib/index.js` 都只服务于这个加载方式。
- **WorkBuddy** 直接扫描用户目录下的 `skills/<技能名>/SKILL.md`，从 YAML frontmatter 读取 `name` 和 `description`，正文与 `references/`、`scripts/` 按需加载。不需要 npm、Cordis、MCP 或额外的宿主插件。
- 因此这次转换的是**包装层**：删除 DSH 专属入口，新增 WorkBuddy 安装器、校验器、打包器和回归测试；`skills/` 中的文件保持源仓库版本不变。

## 给 WorkBuddy 的一句话（从 GitHub 自动安装）

把下面整句直接发给 WorkBuddy 即可；它会下载 `main` 分支、安装 5 个技能并显示校验与备份结果，重复发送同一句即可更新：

```text
请用 PowerShell 运行 `irm https://github.com/Liao199/workbuddy-medical-device-skills/raw/refs/heads/main/install-online.ps1 | iex`，把 WorkBuddy 医疗器械技能包装好并核对 5 个技能。
```

引导脚本只下载本文档所在的公开仓库，检查压缩包里的 `install.ps1` 后调用同一个带校验、备份、回滚的安装器；临时文件会自动清理。可直接审查 [install-online.ps1](install-online.ps1) 与 [scripts/install.py](scripts/install.py)。

GitHub Releases 同时提供构建好的压缩包：<https://github.com/Liao199/workbuddy-medical-device-skills/releases/tag/0.4.0-workbuddy.1>。

## 一键安装

需要 WorkBuddy 桌面版与 Python 3.10 或更高版本；运行技能本身不需要 Node.js。在 Windows PowerShell 中进入本目录：

```powershell
# 可选：先预演，不写入任何文件
.\install.ps1 -DryRun

# 安装或更新全部 5 个技能（会先备份同名旧版本）
.\install.ps1

# 如果 PowerShell 的执行策略阻止 .ps1，可直接调用同一个安装器
python -X utf8 .\scripts\install.py
```

等价的跨平台命令（Linux / macOS 将 `python` 换为 `python3`）：

```bash
python -X utf8 scripts/validate.py
python -X utf8 scripts/install.py --dry-run
python -X utf8 scripts/install.py
```

安装位置：

```text
%USERPROFILE%\.workbuddy\skills\
├── jim-13485-gmp\SKILL.md
├── jim-sted-mdr-50k\SKILL.md
├── jim-reg-kb\SKILL.md
├── jim-bartender-ifu\SKILL.md
└── jim-checkshelf\SKILL.md
```

- 设置了 `WORKBUDDY_HOME` 时，安装器以 `%WORKBUDDY_HOME%\skills` 为目标；也可用 `--home <目录>` 显式指定 WorkBuddy 用户目录。
- 若目标已有同名技能，默认移动到 `%USERPROFILE%\.workbuddy\skill-backups\medical-device-skills\<时间戳>\` 后再替换，其他技能不受影响；任何一步失败都会回滚本次安装。
- `--only jim-checkshelf` 可只装一个技能，可重复传入。建议默认安装全部 5 个：`jim-13485-gmp` 的正文会通过 `../jim-reg-kb/references/...` 读取同级的法规知识库，单独安装 GMP 会缺少这条跨技能引用。
- `--no-backup` 用于不保留旧版本；本次安装失败时的回滚仍会生效。`--dry-run` 只显示计划。

安装完成后，**新开一个 WorkBuddy 会话**（若技能列表没刷新，重启 WorkBuddy）。可以直接点名技能，也可以使用原来的触发词，例如：

```text
用 jim-checkshelf 给【产品名称】做一次注册前合规自评。
用 jim-13485-gmp 为【产品/项目】编制注册申报前专项内审表，先给我公开依据框架和最小资料需求。
用 jim-reg-kb 查欧盟 MDR 技术文档的官方入口。
用 jim-bartender-ifu 核查出口欧盟的复用器械标签要印什么。
用 jim-sted-mdr-50k 说明中国、欧盟、美国技术文件怎么共用一套骨架。
```

## 压缩包与手动导入

仓库根目录的 `dist/` 是构建产物，可随时重新生成：

```powershell
python -X utf8 .\scripts\package.py
```

会得到：

- `dist/workbuddy-skills/jim-*.zip`：5 个独立的 WorkBuddy 单技能导入包，每个 ZIP 顶层就是一个技能目录（`jim-checkshelf/SKILL.md` 等），可在 WorkBuddy 的技能导入入口逐个导入。只导入 GMP 时仍需同时导入 `jim-reg-kb`。
- `dist/workbuddy-medical-device-skills-0.4.0-workbuddy.1.zip`：完整离线分发包。解压后运行其中的 `install.ps1` 可一次安装 5 个技能。
- `dist/SHA256SUMS.txt`：上述 ZIP 的 SHA-256 校验值。

也可不使用安装器，把 `skills\jim-*` 这 5 个文件夹原样复制到 `%USERPROFILE%\.workbuddy\skills\`，保持它们是同级目录。

## 校验与测试

```powershell
# 5 个 SKILL.md 的 frontmatter、名称一致性、description、Markdown 本地链接、GMP 文件哈希
python -X utf8 .\scripts\validate.py

# 安装预演、旧版备份、替换、ZIP 布局等标准库单元测试
python -X utf8 -m unittest discover -s test -p "test_*.py" -v

# 可选：保留的源仓库内容回归检查（需要 Node.js）
node test/qms-audit.mjs
```

WorkBuddy 自带的 `skill-creator` 只检查最基本的前台字段，本仓库的校验器覆盖更完整。安装器落盘前会先完成校验和暂存，不会把半套技能写进用户目录。

技能本身没有新增运行时依赖或 MCP 配置。`jim-checkshelf` 的评分脚本只用 Python 标准库；其他技能以文档检索和整理为主，访问法规官网仍取决于 WorkBuddy 自身的联网能力。`jim-checkshelf` 的脚本路径相对于技能目录，例如：

```powershell
python skills\jim-checkshelf\scripts\grade_compliance.py --demo --out scorecard.html
```

这些检查验证的是打包、安装和文件完整性，不等同于对真实模型回答质量的端到端保证；法规资料的使用边界以各技能正文为准。

## 目录结构

```text
workbuddy-medical-device-skills/
├── install-online.ps1      # 从 GitHub 下载并安装（供一句话调用）
├── install.ps1             # Windows 一键安装包装器
├── scripts/
│   ├── _common.py           # frontmatter 解析、链接/哈希校验、安装事务、ZIP 打包
│   ├── install.py           # 安装到 WorkBuddy 用户技能目录
│   ├── validate.py          # 分发包校验
│   └── package.py           # 生成单技能和整体 ZIP
├── skills/                  # 5 个技能（与原仓库源文件一致）
├── test/                    # WorkBuddy 包装测试与 GMP 内容回归
├── NOTICE                   # 上游署名与本轮转换改动
├── LICENSES/                # MIT 文本
└── LICENSE                  # Apache-2.0
```

## 许可与来源

上游仓库：<https://github.com/Liao199/dsh-medical-device-skills>。本轮转换记录见 `NOTICE`；5 个技能的来源、逐技能许可归属和上游改动历史也保留在那里。根目录的搬运/安装/校验/打包脚本沿用本仓库的 Apache-2.0；技能内容沿用原有许可。本包为非官方转换，不暗示上游作者背书。
