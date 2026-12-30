#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy native Expert validation, registration and packaging helpers."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path

from _common import (
    NAME_RE,
    ROOT,
    SKILL_NAMES,
    ValidationError,
    _read_text,
    _timestamp,
    check_local_links,
    discover_skills,
    validate_package,
)


EXPERT_NAME = "medical-device-regulatory-expert"
EXPERT_VERSION = "1.1.0"
EXPERT_DISPLAY_NAME = "BHKY合规领航员"
EXPERT_CATEGORY = "12-IndustryConsultant"
EXPERT_AGENT = f"agents/{EXPERT_NAME}.md"
EXPERT_AVATAR = "avatars/expert.png"
VALID_CATEGORIES = {
    "01-ProductDesign",
    "02-Engineering",
    "03-GameSpatial",
    "04-DataAI",
    "05-MarketingGrowth",
    "06-ContentCreative",
    "07-SalesCommerce",
    "08-FinanceInvestment",
    "09-OperationsHR",
    "10-ProjectQuality",
    "11-SecurityCompliance",
    "12-IndustryConsultant",
}


@dataclass(frozen=True)
class ExpertValidationReport:
    name: str
    version: str
    display_name_zh: str
    skills: tuple[str, ...]
    avatar_width: int
    avatar_height: int
    avatar_bytes: int
    local_links: int


def expert_source(root: Path = ROOT) -> Path:
    return Path(root).resolve() / "expert" / EXPERT_NAME


def _require_i18n(plugin: dict[str, object], field: str) -> dict[str, str]:
    value = plugin.get(field)
    if not isinstance(value, dict) or not all(isinstance(value.get(lang), str) and value[lang].strip() for lang in ("en", "zh")):
        raise ValidationError(f"plugin.json: {field} 必须同时包含非空的 en 和 zh")
    return value  # type: ignore[return-value]


def _tree_hashes(directory: Path) -> dict[str, str]:
    ignored = {"__pycache__", ".DS_Store"}
    return {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
        and path.suffix != ".pyc"
        and not any(part in ignored for part in path.relative_to(directory).parts)
    }


def validate_expert_package(root: Path = ROOT) -> ExpertValidationReport:
    """Validate the WorkBuddy Agent expert and its bundled skills against the local spec."""
    root = Path(root).resolve()
    skill_report = validate_package(root, require_complete=True)
    expert = expert_source(root)
    plugin_path = expert / ".codebuddy-plugin" / "plugin.json"
    agent_path = expert / EXPERT_AGENT
    avatar_path = expert / EXPERT_AVATAR
    for required in (plugin_path, agent_path, avatar_path, expert / "README.md"):
        if not required.is_file():
            raise ValidationError(f"专家包缺少文件：{required.relative_to(expert)}")

    try:
        plugin = json.loads(_read_text(plugin_path))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"专家 plugin.json 不是有效 JSON：{exc}") from exc
    if not isinstance(plugin, dict):
        raise ValidationError("专家 plugin.json 顶层必须是对象")
    for field in ("name", "version", "description", "expertType", "agentName", "plugin"):
        if not isinstance(plugin.get(field), str) or not plugin[field].strip():
            raise ValidationError(f"plugin.json: 缺少必填字段 {field}")
    if plugin["name"] != EXPERT_NAME or plugin["plugin"] != EXPERT_NAME:
        raise ValidationError(f"plugin.json: name/plugin 必须为 {EXPERT_NAME}")
    if not NAME_RE.fullmatch(plugin["name"]):
        raise ValidationError("plugin.json: name 必须为 kebab-case")
    if not re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"]):
        raise ValidationError("plugin.json: version 必须为 MAJOR.MINOR.PATCH")
    if plugin["version"] != EXPERT_VERSION:
        raise ValidationError(f"plugin.json: 版本应为 {EXPERT_VERSION}")
    if plugin["expertType"] != "agent":
        raise ValidationError("plugin.json: 本专家必须为 agent 型")
    if plugin["agentName"] != EXPERT_NAME or plugin["agentName"] == "team-lead":
        raise ValidationError("plugin.json: agentName 必须为有业务语义的专家 ID")
    display_name = _require_i18n(plugin, "displayName")
    _require_i18n(plugin, "profession")
    description = _require_i18n(plugin, "displayDescription")
    default_prompt = _require_i18n(plugin, "defaultInitPrompt")
    if not 40 <= len(description["zh"]) <= 50:
        raise ValidationError(f"displayDescription.zh 应为 40–50 字，当前 {len(description['zh'])} 字")
    if plugin.get("categoryId") not in VALID_CATEGORIES:
        raise ValidationError("plugin.json: categoryId 不在 WorkBuddy 分类表内")
    if plugin.get("avatar") != EXPERT_AVATAR:
        raise ValidationError(f"plugin.json: avatar 应为 {EXPERT_AVATAR}")
    if not isinstance(plugin.get("agents"), list) or plugin["agents"] != [f"./{EXPERT_AGENT}"]:
        raise ValidationError("plugin.json: agents 路径无效")
    if not isinstance(plugin.get("skills"), list) or set(plugin["skills"]) != {f"./skills/{name}" for name in SKILL_NAMES}:
        raise ValidationError("plugin.json: skills 必须完整声明 5 个内置技能")
    for relative in plugin["skills"]:
        skill_dir = (expert / relative.removeprefix("./")).resolve()
        try:
            skill_dir.relative_to(expert.resolve())
        except ValueError as exc:
            raise ValidationError(f"plugin.json: 技能路径越出专家目录：{relative}") from exc
        if not (skill_dir / "SKILL.md").is_file():
            raise ValidationError(f"plugin.json: 技能路径缺少 SKILL.md：{relative}")

    tags = plugin.get("tags")
    prompts = plugin.get("quickPrompts")
    if not isinstance(tags, list) or len(tags) != 3:
        raise ValidationError("plugin.json: tags 必须固定为 3 个")
    if not isinstance(prompts, list) or len(prompts) != 3:
        raise ValidationError("plugin.json: quickPrompts 必须固定为 3 个")
    for field, entries in (("tags", tags), ("quickPrompts", prompts)):
        for entry in entries:
            if not isinstance(entry, dict) or not all(isinstance(entry.get(lang), str) and entry[lang].strip() for lang in ("en", "zh")):
                raise ValidationError(f"plugin.json: {field} 每项必须包含 en 和 zh")
    for lang in ("en", "zh"):
        if prompts[0][lang] != default_prompt[lang]:
            raise ValidationError(f"plugin.json: defaultInitPrompt.{lang} 必须与 quickPrompts 第一条一致")

    # Agent file must follow the official frontmatter contract: name matches, no tools field.
    agent_raw = _read_text(agent_path)
    match = re.match(r"^---\n(.*?)\n---\n", agent_raw, re.DOTALL)
    if not match:
        raise ValidationError("专家 Agent MD 缺少有效 YAML frontmatter")
    frontmatter = match.group(1)
    if not re.search(rf"^name:\s*{re.escape(EXPERT_NAME)}\s*$", frontmatter, re.M):
        raise ValidationError("专家 Agent MD 的 name 与文件名不一致")
    if not re.search(r"^description:\s*\S", frontmatter, re.M):
        raise ValidationError("专家 Agent MD 缺少 description")
    if re.search(r"^tools\s*:", frontmatter, re.M):
        raise ValidationError("专家 Agent MD frontmatter 禁止声明 tools")
    for skill_name in SKILL_NAMES:
        if skill_name not in match.group(0):
            raise ValidationError(f"专家 Agent MD 未声明已装载技能 {skill_name}")
        if skill_name not in agent_raw[match.end():]:
            raise ValidationError(f"专家 Agent MD 正文缺少技能路由 {skill_name}")
    for marker in ("[TODO", "{{", "}}"):
        if marker in agent_raw or marker in _read_text(plugin_path) or marker in _read_text(expert / "README.md"):
            raise ValidationError(f"专家包仍包含模板占位符：{marker}")

    # Bundled skills are self-contained and byte-identical to the top-level published copies.
    bundled = discover_skills(expert / "skills")
    if {skill.name for skill in bundled} != set(SKILL_NAMES):
        raise ValidationError("专家包内置技能集合不完整")
    links = check_local_links(expert / "skills", bundled)
    if links != skill_report.local_links:
        raise ValidationError("专家包内置技能的相对链接数量与主技能包不一致")
    for name in SKILL_NAMES:
        if _tree_hashes(expert / "skills" / name) != _tree_hashes(root / "skills" / name):
            raise ValidationError(f"专家包内置技能与主技能包内容不一致：{name}")

    # Avatar: PNG, 512x512, <=500KB as required by the expert avatar spec.
    avatar_bytes = avatar_path.read_bytes()
    if len(avatar_bytes) > 500 * 1024:
        raise ValidationError("专家头像超过 500KB")
    if not avatar_bytes.startswith(b"\x89PNG\r\n\x1a\n") or avatar_bytes[12:16] != b"IHDR":
        raise ValidationError("专家头像必须为 PNG")
    width, height = struct.unpack(">II", avatar_bytes[16:24])
    if (width, height) != (512, 512):
        raise ValidationError(f"专家头像必须为 512×512，当前 {width}×{height}")

    return ExpertValidationReport(
        name=plugin["name"],
        version=plugin["version"],
        display_name_zh=display_name["zh"],
        skills=tuple(skill.name for skill in bundled),
        avatar_width=width,
        avatar_height=height,
        avatar_bytes=len(avatar_bytes),
        local_links=links,
    )


def _expert_marketplace_manifest(plugin: dict[str, object], existing_bytes: bytes | None) -> dict[str, object]:
    if existing_bytes:
        try:
            manifest = json.loads(existing_bytes.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError(f"现有 my-experts marketplace.json 不是有效 JSON：{exc}") from exc
        if not isinstance(manifest, dict):
            raise ValidationError("现有 my-experts marketplace.json 顶层必须是对象")
    else:
        manifest = {
            "name": "my-experts",
            "description": "my-experts marketplace (auto-generated)",
            "plugins": [],
        }
    plugins = manifest.get("plugins")
    if not isinstance(plugins, list):
        raise ValidationError("现有 my-experts marketplace.json 的 plugins 必须是数组")
    entry = {
        "name": plugin["name"],
        "source": f"./plugins/{EXPERT_NAME}",
        "description": plugin["description"],
        "version": plugin["version"],
    }
    replaced = False
    updated: list[object] = []
    for current in plugins:
        if isinstance(current, dict) and (current.get("name") == entry["name"] or current.get("source") == entry["source"]):
            updated.append(entry)
            replaced = True
        else:
            updated.append(current)
    if not replaced:
        updated.append(entry)
    manifest["plugins"] = updated
    return manifest


def install_expert(
    root: Path,
    home: Path,
    *,
    dry_run: bool = False,
    backup: bool = True,
    session_id: str | None = None,
) -> dict[str, object]:
    """Install into my-experts and update marketplace.json with backup/rollback."""
    report = validate_expert_package(root)
    source = expert_source(root)
    home = Path(home).expanduser().resolve()
    marketplace = home / "plugins" / "marketplaces" / "my-experts"
    plugins_root = marketplace / "plugins"
    target = plugins_root / EXPERT_NAME
    manifest_path = marketplace / ".codebuddy-plugin" / "marketplace.json"
    existing_manifest = manifest_path.read_bytes() if manifest_path.is_file() else None
    plugin = json.loads(_read_text(source / ".codebuddy-plugin" / "plugin.json"))
    new_manifest = _expert_marketplace_manifest(plugin, existing_manifest)
    result: dict[str, object] = {
        "home": home,
        "name": report.name,
        "display_name": report.display_name_zh,
        "target": target,
        "manifest_path": manifest_path,
        "existing": target.exists() or target.is_symlink(),
        "dry_run": dry_run,
        "backup_root": None,
    }
    if dry_run:
        return result

    home.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".expert-staging-", dir=str(home)))
    backup_root: Path | None = None
    previous: Path | None = None
    marker = (session_id or os.environ.get("CODEBUDDY_SESSION_ID") or f"local-install-{uuid.uuid4()}").strip()
    if not marker:
        marker = f"local-install-{uuid.uuid4()}"
    manifest_written = False
    moved_new = False
    try:
        shutil.copytree(source, staging / EXPERT_NAME)
        (staging / EXPERT_NAME / ".created-by-session").write_text(marker, encoding="utf-8", newline="\n")
        if backup and (target.exists() or target.is_symlink() or existing_manifest is not None):
            base = home / "skill-backups" / "medical-device-regulatory-expert" / _timestamp()
            backup_root = base
            suffix = 1
            while backup_root.exists():
                backup_root = base.with_name(base.name + f"-{suffix}")
                suffix += 1
            backup_root.mkdir(parents=True, exist_ok=True)
        plugins_root.mkdir(parents=True, exist_ok=True)
        if target.exists() or target.is_symlink():
            if backup_root is not None:
                previous = backup_root / EXPERT_NAME
            else:
                previous = staging / "_previous" / EXPERT_NAME
                previous.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), str(previous))
        if existing_manifest is not None and backup_root is not None:
            (backup_root / "marketplace.json.before").write_bytes(existing_manifest)
        shutil.move(str(staging / EXPERT_NAME), str(target))
        moved_new = True
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_manifest = manifest_path.with_suffix(".json.tmp-" + uuid.uuid4().hex[:8])
        temporary_manifest.write_text(
            json.dumps(new_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        os.replace(temporary_manifest, manifest_path)
        manifest_written = True
        result["backup_root"] = str(backup_root) if backup_root is not None else None
        return result
    except BaseException:
        if manifest_written:
            if existing_manifest is not None:
                manifest_path.write_bytes(existing_manifest)
            else:
                manifest_path.unlink(missing_ok=True)
        if moved_new and target.exists():
            shutil.rmtree(target, ignore_errors=True)
        if previous is not None and previous.exists() and not target.exists():
            plugins_root.mkdir(parents=True, exist_ok=True)
            shutil.move(str(previous), str(target))
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def package_expert_zip(root: Path, output_dir: Path) -> Path:
    """Create a native expert ZIP with a single top-level expert directory."""
    validate_expert_package(root)
    source = expert_source(root)
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{EXPERT_NAME}.zip"
    temporary = destination.with_suffix(".zip.tmp-" + uuid.uuid4().hex[:8])
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for file_path in sorted(source.rglob("*")):
                if not file_path.is_file():
                    continue
                relative = file_path.relative_to(source)
                if any(part in {"__pycache__", ".DS_Store", ".git"} for part in relative.parts):
                    continue
                if any(part.startswith(".") and part not in {".codebuddy-plugin"} for part in relative.parts):
                    continue
                if file_path.suffix == ".pyc":
                    continue
                archive.write(file_path, (Path(EXPERT_NAME) / relative).as_posix())
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return destination
