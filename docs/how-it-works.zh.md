# BHKY合规领航员：实现方式与能力边界

本文说明本仓库里的 **1 个原生专家** 和 **5 个技能** 是怎么落地的、各自能交付什么、以及不能替代什么。它是实现说明，不是监管意见。

## 1. 总体实现

```text
用户问题
  → BHKY合规领航员（Agent）
      → 识别市场、阶段、交付物
      → 路由到 1 个或多个技能
          → 读取 SKILL.md 工作流
          → 按需加载 references/
          → 需要时运行 scripts/
      → 输出结论、依据、缺口和下一步
```

实现分三层：

| 层 | 文件 | 做什么 |
|---|---|---|
| 专家卡片 | [`plugin.json`](../expert/medical-device-regulatory-expert/.codebuddy-plugin/plugin.json) | 声明专家名、职业、分类、头像、3 个标签、3 条引导提问，并挂载 5 个技能 |
| 专家大脑 | [`medical-device-regulatory-expert.md`](../expert/medical-device-regulatory-expert/agents/medical-device-regulatory-expert.md) | 规定路由规则、证据台账、输出顺序和禁止编造的边界 |
| 技能本体 | [`skills/`](../skills) | 每个技能自带触发词、工作流、参考资料；评分技能另带可执行脚本 |

专家 ID 保持 `medical-device-regulatory-expert`，展示名是 **BHKY合规领航员**。这样改名不会打断 WorkBuddy 已有的专家目录和注册记录。

## 2. 专家怎么工作

专家不是把五个技能的正文一次性塞进上下文，而是按问题路由：

1. 先确认产品、目标市场、器械类别、当前阶段和期望交付物。
2. 单一问题只加载最匹配的技能。
3. 跨市场申报按依赖顺序组合技能：先路径，再技术文件，再标签、体系或评分。
4. 把信息分成「用户已提供 / 公开来源 / 待核实 / AI 建议」。
5. 先给结论和行动清单，再给依据、假设和缺口。

跨市场申报的典型链路：

```text
jim-reg-kb          定路径、分类线索和官方入口
    → jim-sted-mdr-50k   搭 STED 六章和技术文件映射
    → jim-bartender-ifu  补标签、IFU、符号和再处理信息
    → jim-13485-gmp      补体系、验证、灭菌和注册前内审
    → jim-checkshelf     把缺口量化成 0–5 分和整改优先级
```

证据规则写在专家 Agent 里：缺失资料标「待提供」或「待核实」，不编造条款号、文件编号、证书号、链接或原文引述。企业程序和记录只在当前会话使用，不写回技能目录或仓库。

## 3. 五个技能能做什么

### `jim-13485-gmp`：质量体系与注册前内审

入口：[SKILL.md](../skills/jim-13485-gmp/SKILL.md)

能做：

- 搭 ISO 13485:2016 质量手册和程序文件框架。
- 梳理工艺验证 IQ/OQ/PQ、复用器械再处理验证、灭菌确认路径。
- 生成注册申报前专项内审表、变更自查和整改待办。
- 先读受控文件清单，再筛选下一批最小资料。

实现要点：遇到注册前内审时，技能优先进入 [专项内审工作流](../skills/jim-13485-gmp/references/注册申报前专项内审工作流.md)，而不是直接套通用文档模板。仅有目录时走 [清单接收与映射](../skills/jim-13485-gmp/references/受控文件清单接收与映射.md)。

### `jim-sted-mdr-50k`：技术文件 / STED

入口：[SKILL.md](../skills/jim-sted-mdr-50k/SKILL.md)

能做：

- 以 IMDRF STED 六章搭一套可复用的技术文件骨架。
- 映射欧盟 MDR Annex II/III、美国 510(k) Summary / eSTAR、中国 121/122 号公告资料、日本技术资料。
- 输出章节对照、撰写要点和提交前自查表。

实现要点：市场差异不靠临场记忆，而是读取 [技术文件STED知识库](../skills/jim-sted-mdr-50k/references/技术文件STED知识库.md) 的结构对照和撰写要点。

### `jim-reg-kb`：法规与注册资料库

入口：[SKILL.md](../skills/jim-reg-kb/SKILL.md)

能做：

- 按市场、阶段和专题检索注册路径与官方入口。
- 覆盖 NMPA、FDA、EU MDR、PMDA，以及 UDI、生物相容性、临床评价、PMS、变更延续、软件网络安全等专题。
- 为其他技能提供可追溯的来源索引。

实现要点：`references/` 下有 20 余个专题枢纽。技能按问题加载 1–2 个枢纽，而不是把全库一次性读入。索引见 [references/README.md](../skills/jim-reg-kb/references/README.md)。

### `jim-bartender-ifu`：标签与说明书

入口：[SKILL.md](../skills/jim-bartender-ifu/SKILL.md)

能做：

- 对照中国局令 6 号、欧盟 MDR Annex I 第 23 条、MDCG 2019-15、FDA 21 CFR 801/809。
- 生成标签要素核对表和 IFU 内容框架。
- 检查 ISO 15223-1 符号、灭菌信息、再处理信息和 UDI 体现。

实现要点：市场要求、符号版本和检查表都集中在 [标签与IFU知识库](../skills/jim-bartender-ifu/references/标签与IFU知识库.md)，按章节加载。

### `jim-checkshelf`：合规量化评分

入口：[SKILL.md](../skills/jim-checkshelf/SKILL.md)

能做：

- 按 8 个维度做 0–5 分自评：注册路径、技术文件、风险管理、临床评价、标签 IFU、软件网络安全、上市后监管、质量体系。
- 生成自包含 HTML 评分卡，含 SVG 雷达图、明细表和改进建议。
- 输出 JSON，便于复评对比。

实现要点：确定性计算不交给模型临场编写，而是运行 [grade_compliance.py](../skills/jim-checkshelf/scripts/grade_compliance.py)。脚本只用 Python 标准库。

```powershell
python skills\jim-checkshelf\scripts\grade_compliance.py --demo --out scorecard.html
python skills\jim-checkshelf\scripts\grade_compliance.py --input scores.json --out report.html --json result.json
```

## 4. WorkBuddy 里怎么被调用

安装后有两种用法：

1. **选专家**：打开 WorkBuddy → 专家中心 → 我的专家 → **BHKY合规领航员**。适合跨技能问题。
2. **点名技能**：在新会话里直接说 `用 jim-checkshelf` 或 `用 jim-13485-gmp`。适合单点任务。

专家包自带一份完整的 `skills/` 副本，所以只装专家也能离线使用 5 个技能。仓库根目录的 `skills/` 是同一批技能的独立安装副本，内容逐文件保持一致。

## 5. 能交付的结果

| 你给的输入 | 可以拿到 |
|---|---|
| 产品、市场、类别、阶段 | 注册路径判断、资料缺口、下一步 |
| 目标市场列表 | 中/欧/美技术文件映射和章节骨架 |
| 企业程序、记录或受控文件清单 | 注册前内审表、覆盖台账、待补资料 |
| 标签稿或 IFU 草稿 | 要素核对、缺项和修正建议 |
| 8 维评分和证据备注 | HTML 雷达图评分卡、JSON 结果、整改优先级 |

## 6. 不能做什么

- 不替代监管机构、公告机构或正式审核结论。
- 不把公开资料转录当成法规全文；使用前仍要复核官方最新版本。
- 不在缺少证据时判“符合”或“不符合”。
- 不把企业内部文件写回公共仓库。
- 不凭空生成官方链接、条款号、证书号或文件编号。

一句话：它把分散的注册、技术文件、质量体系、标签和评分方法收成一个可路由、可追溯、可复用的 WorkBuddy 专家；结论的力度取决于你提供的证据和当时可核验的公开来源。
