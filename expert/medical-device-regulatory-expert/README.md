# BHKY合规领航员（BHKY Compliance Navigator）

WorkBuddy 原生 **Agent 型专家**，打包了 5 个医疗器械注册与合规技能。它把分散的法规资料、技术文档、质量体系、标签 IFU 和评分工具整合为一位可立即对话的专家。

## 专家信息

| 字段 | 内容 |
|---|---|
| 专家 ID / `name` | `medical-device-regulatory-expert` |
| 显示名 | BHKY合规领航员（BHKY Compliance Navigator） |
| 职业定位 | 医疗器械注册与合规顾问 |
| 类型 | `agent`（单专家） |
| 分类 | `12-IndustryConsultant`（行业顾问） |
| 版本 | 1.1.0 |
| 内置技能 | `jim-13485-gmp`、`jim-sted-mdr-50k`、`jim-reg-kb`、`jim-bartender-ifu`、`jim-checkshelf` |

## 能做什么

- **注册路径**：按市场、分类和阶段整理 NMPA、FDA、欧盟 MDR、PMDA 的路径与官方入口。
- **技术文档**：以 STED 六章为骨架，映射多市场技术文件结构并列出证据缺口。
- **质量体系与内审**：ISO 13485 / GMP 文档框架、工艺与灭菌确认、注册申报前专项内审、受控文件清单映射。
- **标签与说明书**：标签要素检查、IFU 内容框架、符号与再处理信息核查。
- **合规量化评分**：按 8 个维度 0–5 分自评，可生成带雷达图的自包含 HTML 评分卡。

## 立即启用

本专家包由仓库根目录的安装器一并安装到 WorkBuddy 用户专家中心：

```powershell
.\install.ps1
```

或直接将本目录放到：

```text
%USERPROFILE%\.workbuddy\plugins\marketplaces\my-experts\plugins\medical-device-regulatory-expert\
```

然后运行仓库内的安装器/注册器，使 `my-experts/.codebuddy-plugin/marketplace.json` 登记该专家。安装后打开 WorkBuddy 的专家中心，在「我的专家」中刷新或重启应用，即可选择 **BHKY合规领航员**。

## 三个引导问题

1. 我是医疗器械注册与合规顾问。先告诉我产品名称、目标市场、器械类别和当前阶段，我会帮你判断注册路径、资料缺口和下一步。
2. 请对比中国、欧盟和美国的主要注册路径，并告诉我下一步要准备哪些核心资料。
3. 请对以下产品资料做一次合规差距评估，输出评分、证据缺口和整改优先级。

## 包结构

```text
medical-device-regulatory-expert/
├── .codebuddy-plugin/plugin.json   # WorkBuddy 专家元数据、技能与展示字段
├── agents/medical-device-regulatory-expert.md  # 专家系统提示词与技能路由
├── skills/                          # 5 个内置技能，可离线加载
├── avatars/expert.png               # 512×512 PNG 专家头像
├── README.md
├── LICENSE / LICENSES/ / NOTICE     # 上游署名与许可
```

## 许可与说明

专家包装、提示词与路由由本项目提供；内置技能沿用各自原有许可与上游署名，详见 `NOTICE` 和技能目录内的 `LICENSE.md`。本专家输出为专业方法论、资料导航与自评工具，不替代监管机构或公告机构的正式裁定。
