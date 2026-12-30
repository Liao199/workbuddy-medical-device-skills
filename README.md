# WorkBuddy medical-device skills + native Expert

This repository converts [Liao199/dsh-medical-device-skills](https://github.com/Liao199/dsh-medical-device-skills) into a **native WorkBuddy delivery package**:

- **One selectable Agent Expert** — “BHKY合规领航员 / BHKY Compliance Navigator” (`medical-device-regulatory-expert`) — registered in **Expert Center → My Experts**.
- **Five independent WorkBuddy user skills** — `jim-13485-gmp`, `jim-sted-mdr-50k`, `jim-reg-kb`, `jim-bartender-ifu`, `jim-checkshelf` — with upstream content preserved.
- One installer for skills, the expert directory and the native `my-experts` marketplace registry, with backups and rollback.

![Registered compliance navigator avatar](expert/medical-device-regulatory-expert/avatars/expert.png)

## Native Expert

| Field | Value |
|---|---|
| Expert ID | `medical-device-regulatory-expert` |
| Display name | BHKY合规领航员 / BHKY Compliance Navigator |
| Profession | 医疗器械注册与合规顾问 / Medical Device Regulatory & Compliance Advisor |
| Type | `agent` |
| Category | `12-IndustryConsultant` |
| Version | 1.1.0 |
| Bundled skills | All five skills above, offline and self-contained |

The expert package contains the WorkBuddy v2 metadata in `.codebuddy-plugin/plugin.json`, an Agent prompt with skill routing in `agents/medical-device-regulatory-expert.md`, a 512×512 PNG avatar, and complete copies of all five skills under `skills/`. See [how the expert and skills are implemented](docs/how-it-works.zh.md) for the routing chain, deliverables, and limits. Installation writes the native `plugins/marketplaces/my-experts/.codebuddy-plugin/marketplace.json` entry and an adoption marker, then open WorkBuddy and choose **BHKY合规领航员** in Expert Center. No npm, Cordis, MCP or host-plugin runtime is needed.

## One-sentence install through WorkBuddy

Send this single sentence to WorkBuddy on Windows; it installs or updates both the five standalone skills and the native expert:

```text
请用 PowerShell 运行 `irm https://github.com/Liao199/workbuddy-medical-device-skills/releases/download/0.5.1-workbuddy.1/install-online-0.5.1.ps1 | iex`，把 WorkBuddy 医疗器械技能包和“BHKY合规领航员”原生专家装好并核对；如果 GitHub 下载超时请自动重试几次。
```

The bootstrap downloads this public repository, checks for `install.ps1`, then uses the same validated, backed-up, rollback-capable installer. Built archives are available at <https://github.com/Liao199/workbuddy-medical-device-skills/releases/tag/0.5.1-workbuddy.1>.

## Install locally

Python 3.10+ is needed for the installer; Node.js is not needed to use the skills or Expert.

```powershell
.\install.ps1 -DryRun       # preview, writes nothing
.\install.ps1               # skills + native expert, with backups
# If script execution is disabled:
python -X utf8 .\scripts\install.py
```

On Linux/macOS use `python3 -X utf8 scripts/install.py`. The WorkBuddy home is selected from `--home DIR`, `WORKBUDDY_HOME`, `WORKBUDDY_CONFIG_DIR`, or `~/.workbuddy`.

- Standalone skills are copied to `<home>/skills/`.
- The Expert is copied to `<home>/plugins/marketplaces/my-experts/plugins/medical-device-regulatory-expert/` and registered in that marketplace's `.codebuddy-plugin/marketplace.json`; existing unrelated marketplace entries are preserved.
- Existing skills are backed up under `<home>/skill-backups/medical-device-skills/<timestamp>/`; the previous expert and marketplace manifest are backed up under `<home>/skill-backups/medical-device-regulatory-expert/<timestamp>/`.
- `--no-skills` installs the Expert only. `--no-expert` or `--only NAME` installs skills only. `--no-backup` skips retained backups; `--dry-run` previews.
- Start a new WorkBuddy conversation, or refresh/restart WorkBuddy before selecting the Expert in Expert Center.

For an Expert-only source install, run `python -X utf8 scripts/install.py --no-skills`.

## Package and verify

```powershell
python -X utf8 .\scripts\validate.py
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
python -X utf8 .\scripts\package.py
node test/qms-audit.mjs      # optional upstream content regression, needs Node.js
```

Packaging produces:

- `dist/workbuddy-experts/medical-device-regulatory-expert.zip` — native Expert ZIP with one top-level expert directory, `.codebuddy-plugin/plugin.json`, Agent, avatar and bundled skills.
- `dist/workbuddy-skills/jim-*.zip` — five single-skill WorkBuddy ZIPs (top level `<skill>/SKILL.md`).
- `dist/workbuddy-medical-device-skills-0.5.1-workbuddy.1.zip` — complete offline source bundle; extract and run `install.ps1`.
- `dist/SHA256SUMS.txt` — SHA-256 checksums for all seven ZIP archives.

The checks cover packaging, installation, native marketplace registration, relative links, avatar dimensions/size, skill duplication integrity and source hashes; they do not claim end-to-end model-answer quality. See [README.zh.md](README.zh.md) for full Chinese instructions, the Expert card, routing behavior and license notes.
