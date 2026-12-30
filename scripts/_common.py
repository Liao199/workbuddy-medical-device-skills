#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared validation, installation and packaging helpers (standard library only)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote


PACKAGE_NAME = "workbuddy-medical-device-skills"
PACKAGE_VERSION = "0.5.1-workbuddy.1"
SKILL_NAMES = (
    "jim-13485-gmp",
    "jim-sted-mdr-50k",
    "jim-reg-kb",
    "jim-bartender-ifu",
    "jim-checkshelf",
)
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LOCAL_LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(([^)\n]+)\)")
ROOT = Path(__file__).resolve().parent.parent


class ValidationError(ValueError):
    """The skill package does not satisfy the WorkBuddy packaging contract."""


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    directory: Path
    skill_md: Path
    raw: str
    body: str


@dataclass(frozen=True)
class ValidationReport:
    skills: tuple[Skill, ...]
    local_links: int
    manifest_files: int


def _read_text(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError(f"{path}: 不是有效的 UTF-8 文本 ({exc})") from exc
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        quote = value[0]
        inner = value[1:-1]
        if quote == '"':
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                pass
        return inner.replace("\\" + quote, quote).replace("\\\\", "\\")
    return value


def parse_skill_source(raw: str, label: str = "SKILL.md") -> dict[str, str | str]:
    """Parse the top-level YAML fields WorkBuddy needs without a YAML dependency."""
    text = raw.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValidationError(f"{label}: 缺少 YAML frontmatter 起始分隔线")
    try:
        close = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise ValidationError(f"{label}: 缺少 YAML frontmatter 结束分隔线") from exc

    fields: dict[str, str] = {}
    i = 1
    while i < close:
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", lines[i])
        if not match:
            i += 1
            continue
        key, inline = match.group(1), match.group(2).strip()
        block: list[str] = []
        j = i + 1
        while j < close and (not lines[j].strip() or re.match(r"^\s", lines[j])):
            block.append(lines[j])
            j += 1
        if re.match(r"^[>|][+-]?$", inline):
            parts = [line.strip() for line in block]
            fields[key] = (" ".join(parts) if inline.startswith(">") else "\n".join(parts)).strip()
        elif not inline:
            fields[key] = " ".join(line.strip() for line in block if line.strip()).strip()
        else:
            fields[key] = _unquote(inline)
        i = j
    return {"fields": fields, "body": "\n".join(lines[close + 1 :]).strip()}


def discover_skills(skills_root: Path) -> list[Skill]:
    if not skills_root.is_dir():
        raise ValidationError(f"技能目录不存在：{skills_root}")
    skills: list[Skill] = []
    for directory in sorted(skills_root.iterdir(), key=lambda p: p.name):
        if not directory.is_dir() or directory.name.startswith("."):
            continue
        skill_md = directory / "SKILL.md"
        if not skill_md.is_file():
            raise ValidationError(f"{directory.name}: 缺少 SKILL.md")
        raw = _read_text(skill_md)
        parsed = parse_skill_source(raw, str(skill_md))
        fields = parsed["fields"]
        name = fields.get("name", "").strip()
        description = fields.get("description", "").strip()
        if not name:
            raise ValidationError(f"{skill_md}: frontmatter 缺少 name")
        if not NAME_RE.fullmatch(name):
            raise ValidationError(f"{skill_md}: name 必须是 kebab-case，当前为 {name!r}")
        if name != directory.name:
            raise ValidationError(f"{skill_md}: name={name!r} 与目录名不一致")
        if not description:
            raise ValidationError(f"{skill_md}: frontmatter 缺少 description")
        if len(description) < 20:
            raise ValidationError(f"{skill_md}: description 过短")
        if "<" in description or ">" in description:
            raise ValidationError(f"{skill_md}: description 不能包含尖括号")
        if len(parsed["body"]) < 300:
            raise ValidationError(f"{skill_md}: 技能正文过短")
        skills.append(Skill(name, description, directory, skill_md, raw, parsed["body"]))
    if not skills:
        raise ValidationError(f"没有发现任何技能：{skills_root}")
    return skills


def check_local_links(skills_root: Path, skills: list[Skill]) -> int:
    """Check Markdown links in SKILL.md and references/; never follow URLs or links."""
    checked = 0
    resolved_root = skills_root.resolve()
    for skill in skills:
        markdown_files = [skill.skill_md]
        references = skill.directory / "references"
        if references.is_dir():
            markdown_files.extend(sorted(references.rglob("*.md")))
        for markdown_file in markdown_files:
            text = _read_text(markdown_file)
            for match in LOCAL_LINK_RE.finditer(text):
                target = match.group(1).strip()
                wrapped_in_angles = target.startswith("<") and target.endswith(">")
                if wrapped_in_angles:
                    target = target[1:-1].strip()
                if not target or target.startswith("#") or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
                    continue
                target_no_fragment = unquote(target.split("#", 1)[0])
                if not target_no_fragment:
                    continue
                if not wrapped_in_angles and " \"" in target_no_fragment:
                    target_no_fragment = target_no_fragment.split(" \"", 1)[0]
                candidate = (markdown_file.parent / target_no_fragment).resolve()
                try:
                    candidate.relative_to(resolved_root)
                except ValueError as exc:
                    raise ValidationError(f"{markdown_file}: 本地链接越出 skills 目录：{target}") from exc
                if not candidate.exists():
                    raise ValidationError(f"{markdown_file}: 本地链接目标不存在：{target}")
                checked += 1
    return checked


def check_gmp_manifest(skills_root: Path) -> int:
    gmp = skills_root / "jim-13485-gmp"
    manifest_path = gmp / "manifest.json"
    attestation_path = gmp / "ATTESTATION.md"
    if not manifest_path.is_file() or not attestation_path.is_file():
        raise ValidationError("jim-13485-gmp: 缺少 manifest.json 或 ATTESTATION.md")
    try:
        manifest = json.loads(_read_text(manifest_path))
        entries = manifest["files"]
        actual_manifest = b""
        for entry in entries:
            relative = Path(entry["path"])
            if relative.is_absolute() or ".." in relative.parts:
                raise ValidationError(f"manifest.json 包含不安全的路径：{relative}")
            file_path = gmp / relative
            if not file_path.is_file():
                raise ValidationError(f"manifest.json 列出的文件不存在：{relative}")
            digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
            if digest != entry["sha256"]:
                raise ValidationError(f"{relative}: SHA-256 与 manifest.json 不一致")
            actual_manifest += (relative.as_posix() + "\t" + digest + "\n").encode("utf-8")
        combined = hashlib.sha256(actual_manifest).hexdigest()
        if combined != manifest["manifest_sha256"]:
            raise ValidationError("jim-13485-gmp: manifest_sha256 汇总校验失败")
        if combined not in _read_text(attestation_path):
            raise ValidationError("jim-13485-gmp: ATTESTATION.md 未包含当前汇总哈希")
        return len(entries)
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"jim-13485-gmp: manifest 结构无效 ({exc})") from exc


def validate_package(root: Path = ROOT, *, require_complete: bool = True) -> ValidationReport:
    skills_root = Path(root) / "skills"
    skills = discover_skills(skills_root)
    names = [skill.name for skill in skills]
    if len(set(names)) != len(names):
        raise ValidationError("存在重复的技能名")
    if require_complete and set(names) != set(SKILL_NAMES):
        raise ValidationError(
            "技能集合不符合 WorkBuddy 分发包清单：期望 " + ", ".join(SKILL_NAMES) + "；实际 " + ", ".join(names)
        )
    for skill in skills:
        for forbidden in (".dsh", "cordis.patch", "ctx.skills", "registerProvider"):
            if forbidden in _read_text(skill.skill_md):
                raise ValidationError(f"{skill.skill_md}: 仍含 DSH 专属引用 {forbidden}")
    links = check_local_links(skills_root, skills)
    manifest_files = check_gmp_manifest(skills_root)
    return ValidationReport(tuple(skills), links, manifest_files)


def workbuddy_home(explicit: str | os.PathLike[str] | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_home = os.environ.get("WORKBUDDY_HOME")
    if env_home:
        return Path(env_home).expanduser().resolve()
    config_home = os.environ.get("WORKBUDDY_CONFIG_DIR")
    if config_home:
        return Path(config_home).expanduser().resolve()
    return (Path.home() / ".workbuddy").resolve()


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def install_skills(
    root: Path,
    home: Path,
    *,
    selected: list[str] | None = None,
    dry_run: bool = False,
    backup: bool = True,
) -> dict[str, object]:
    """Validate, stage and move skills into <workbuddy_home>/skills with rollback."""
    report = validate_package(root)
    chosen = list(selected) if selected else [skill.name for skill in report.skills]
    unknown = sorted(set(chosen) - set(SKILL_NAMES))
    if unknown:
        raise ValidationError("未知技能：" + ", ".join(unknown))
    skills_by_name = {skill.name: skill for skill in report.skills}
    home = Path(home).expanduser().resolve()
    target_root = home / "skills"
    actions = []
    for name in chosen:
        target = target_root / name
        actions.append({"name": name, "target": target, "existing": target.exists() or target.is_symlink()})
    result: dict[str, object] = {
        "home": home,
        "target_root": target_root,
        "dry_run": dry_run,
        "planned": actions,
        "installed": [],
        "backups": {},
    }
    if dry_run:
        result["backup_root"] = None
        return result

    home.mkdir(parents=True, exist_ok=True)
    target_root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".medical-device-staging-", dir=str(home)))
    backup_root: Path | None = None
    previous_for_rollback: dict[str, Path] = {}
    installed: list[str] = []
    backups: dict[str, str] = {}
    try:
        for name in chosen:
            shutil.copytree(skills_by_name[name].directory, staging / name)

        if backup:
            base = home / "skill-backups" / "medical-device-skills" / _timestamp()
            backup_root = base
            suffix = 1
            while backup_root.exists():
                backup_root = base.with_name(base.name + f"-{suffix}")
                suffix += 1

        for action in actions:
            name = str(action["name"])
            target = Path(action["target"])
            if target.exists() or target.is_symlink():
                if backup_root is not None:
                    backup_root.mkdir(parents=True, exist_ok=True)
                    previous = backup_root / name
                else:
                    previous = staging / "_previous" / name
                    previous.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(target), str(previous))
                previous_for_rollback[name] = previous
                if backup_root is not None:
                    backups[name] = str(previous)
            shutil.move(str(staging / name), str(target))
            installed.append(name)
        result["installed"] = installed
        result["backups"] = backups
        result["backup_root"] = str(backup_root) if backups and backup_root is not None else None
        return result
    except BaseException:
        # Put the previous installation back if a later skill fails to move.
        for name in reversed(installed):
            target = target_root / name
            try:
                if target.exists() or target.is_symlink():
                    if target.is_dir() and not target.is_symlink():
                        shutil.rmtree(target)
                    else:
                        target.unlink()
            except OSError:
                pass
        for name, previous in previous_for_rollback.items():
            target = target_root / name
            try:
                if previous.exists() and not target.exists():
                    shutil.move(str(previous), str(target))
            except OSError:
                pass
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _iter_skill_files(skill: Skill) -> list[Path]:
    ignored = {"__pycache__", ".DS_Store"}
    return sorted(
        path
        for path in skill.directory.rglob("*")
        if path.is_file()
        and not any(part in ignored for part in path.relative_to(skill.directory).parts)
        and path.suffix != ".pyc"
    )


def package_skill_zip(skill: Skill, output_dir: Path) -> Path:
    """Use WorkBuddy's native single-skill import layout: <name>/SKILL.md."""
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{skill.name}.zip"
    temporary = destination.with_suffix(".zip.tmp-" + uuid.uuid4().hex[:8])
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for file_path in _iter_skill_files(skill):
                arcname = (Path(skill.name) / file_path.relative_to(skill.directory)).as_posix()
                archive.write(file_path, arcname)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return destination


def package_all(root: Path, output_dir: Path) -> list[Path]:
    root = Path(root).resolve()
    output_dir = Path(output_dir).resolve()
    report = validate_package(root)
    from _expert import package_expert_zip, validate_expert_package

    validate_expert_package(root)
    individual_dir = output_dir / "workbuddy-skills"
    outputs = [package_skill_zip(skill, individual_dir) for skill in report.skills]
    outputs.append(package_expert_zip(root, output_dir / "workbuddy-experts"))
    bundle = output_dir / f"{PACKAGE_NAME}-{PACKAGE_VERSION}.zip"
    temporary = bundle.with_suffix(".zip.tmp-" + uuid.uuid4().hex[:8])
    include = (
        "README.md",
        "README.zh.md",
        "LICENSE",
        "LICENSES",
        "NOTICE",
        "skills",
        "expert",
        "docs",
        "scripts",
        "test",
        "install.ps1",
        "install-online.ps1",
    )
    ignored_names = {".git", "dist", "__pycache__", ".pytest_cache", ".DS_Store"}
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for item in include:
                source = root / item
                if not source.exists():
                    continue
                files = [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file())
                for file_path in files:
                    relative = file_path.relative_to(root)
                    if any(part in ignored_names for part in relative.parts) or file_path.suffix == ".pyc":
                        continue
                    archive.write(file_path, (Path(PACKAGE_NAME) / relative).as_posix())
        os.replace(temporary, bundle)
    finally:
        if temporary.exists():
            temporary.unlink()
    outputs.append(bundle)
    checksums = output_dir / "SHA256SUMS.txt"
    checksum_lines = []
    for item in outputs:
        digest = hashlib.sha256(item.read_bytes()).hexdigest()
        checksum_lines.append(f"{digest}  {item.relative_to(output_dir).as_posix()}")
    checksums.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8", newline="\n")
    outputs.append(checksums)
    return outputs
