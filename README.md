# WorkBuddy medical-device skills

This repository converts [Liao199/dsh-medical-device-skills](https://github.com/Liao199/dsh-medical-device-skills) from a DeepSeek Harness (DSH) Cordis bundle into a **native WorkBuddy user-skill package**. The five skills keep their upstream names, bodies, references and triggers:

| Skill | Purpose |
|---|---|
| `jim-13485-gmp` | GMP / ISO 13485 documents, process and sterilization validation, pre-registration internal audits |
| `jim-sted-mdr-50k` | Technical documentation / STED, EU MDR, US 510(k) / eSTAR, CN and JP comparisons |
| `jim-reg-kb` | Medical-device regulatory knowledge base and official-source hubs |
| `jim-bartender-ifu` | Labeling, IFU, symbols and reprocessing information |
| `jim-checkshelf` | Eight-dimension compliance self-score and dependency-free HTML scorecard |

## What changed

DSH mounted the collection through a Cordis plugin (`cordis.patch.yml`, `package.json` and `lib/index.js`). WorkBuddy instead discovers `~/.workbuddy/skills/<name>/SKILL.md` directly and loads `references/` and `scripts/` on demand. The DSH-only wrapper is removed; the skill files are byte-for-byte upstream. No npm, Cordis, MCP or host-plugin installation is needed.

## One-sentence install through WorkBuddy

Send this single sentence to WorkBuddy on Windows:

```text
请用 PowerShell 运行 `irm https://github.com/Liao199/workbuddy-medical-device-skills/raw/refs/heads/main/install-online.ps1 | iex`，把 WorkBuddy 医疗器械技能包装好并核对 5 个技能。
```

The bootstrap script downloads only this public repository, checks for `install.ps1`, and then delegates to the same validating, backup-and-rollback installer. Send the same sentence again to update. Built archives are also available at <https://github.com/Liao199/workbuddy-medical-device-skills/releases/tag/0.4.0-workbuddy.1>.

## Install

Python 3.10+ is needed for the installer; Node.js is not needed to use the skills. On Windows:

```powershell
.\install.ps1 -DryRun       # preview, writes nothing
.\install.ps1               # validate, stage, back up same-name skills, install all five
# If script execution is disabled:
python -X utf8 .\scripts\install.py
```

On Linux/macOS use `python3 -X utf8 scripts/install.py`.

The target is `%USERPROFILE%\.workbuddy\skills` (or `$WORKBUDDY_HOME/skills`). Existing same-name directories are backed up under `%USERPROFILE%\.workbuddy\skill-backups\medical-device-skills\<timestamp>`. The installer validates and stages first and rolls back a failed update. `--home DIR` selects another WorkBuddy home; `--only NAME` installs a subset. Install all five when possible because `jim-13485-gmp` links to a sibling reference in `jim-reg-kb`.

Start a new WorkBuddy conversation (restart WorkBuddy if the skill list did not refresh) and invoke a skill by name, for example “用 jim-checkshelf 给某产品做注册前合规自评”.

## Package and verify

```powershell
python -X utf8 .\scripts\validate.py
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
python -X utf8 .\scripts\package.py
node test/qms-audit.mjs      # optional upstream content regression, needs Node.js
```

`scripts/package.py` creates `dist/workbuddy-skills/<skill>.zip` for WorkBuddy's single-skill ZIP importer (each archive has `<skill>/SKILL.md` at its root), an all-in-one `dist/workbuddy-medical-device-skills-0.4.0-workbuddy.1.zip`, and `dist/SHA256SUMS.txt`. Alternatively extract the all-in-one archive and run its `install.ps1`, or copy the five `skills/jim-*` directories side by side into the WorkBuddy user skills directory.

The checks cover packaging, installation, relative links and source integrity; they do not claim end-to-end model-answer quality. See [README.zh.md](README.zh.md) for the full Chinese instructions, provenance and license notes.
