from __future__ import annotations

import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.layout_keywords import ROLE_KEYWORDS

LANGUAGES = frozenset({"zh-CN", "en"})
AUDIENCES = frozenset({"internal_technical", "external_technical", "executive", "general"})
STATE_STATUSES = frozenset({"initialized", "outline_confirmed", "in_progress", "compiling", "complete"})
ENDING_MODES = frozenset({"none", "generated", "template"})
TEMPLATE_PROFILES = frozenset({"generic", "known_internal_common"})
LAYOUT_STATUSES = frozenset({"unresolved", "partial", "resolved_low_confidence", "resolved_high_confidence"})
WORKFLOW_PHASES = frozenset({"research", "propose", "discuss", "generate", "render", "qa", "confirm", "committed", "revise"})
TODO_KINDS = ("research", "propose", "discuss", "generate", "render", "qa", "confirm_commit")
TODO_STATUSES = frozenset({"pending", "in_progress", "completed", "cancelled"})
ACTIVE_PHASES = frozenset({"research", "propose", "discuss", "generate", "render", "qa", "confirm", "revise"})

Diagnostic = dict[str, str]
JsonDict = dict[str, object]


def diag(severity: str, code: str, message: str, action: str | None = None) -> Diagnostic:
    entry: Diagnostic = {"severity": severity, "code": code, "message": message}
    if action:
        entry["action"] = action
    return entry


def load_json(path: Path, required: bool = True) -> JsonDict | None:
    if not path.exists():
        if required:
            raise FileNotFoundError(path)
        return None
    with path.open("r", encoding="utf-8") as handle:
        return cast(JsonDict, json.load(handle))


def write_json(path: Path, data: JsonDict) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def _default_template() -> JsonDict:
    return {
        "enabled": False,
        "path": None,
        "profile": "generic",
        "layouts": None,
        "layout_status": "unresolved",
    }


def _default_workflow(current_slide_id: int = 0) -> JsonDict:
    return {
        "version": 1,
        "current_slide_id": current_slide_id,
        "resume": {
            "source": "todo",
            "todo_id": "",
            "message": "Start the first incomplete todo.",
        },
        "wip": None,
        "todos": [],
        "delegations": [],
        "artifacts": {},
        "history": [],
    }


def _default_decisions() -> JsonDict:
    return {"global": [], "slide_specific": {}}


def _is_known_profile(template_path: str | None, layouts: object) -> bool:
    if isinstance(layouts, dict):
        layout_names = " ".join(str(value) for value in layouts.values())
        if any(keyword in layout_names for keyword in ROLE_KEYWORDS["cover"]) and "结束" in layout_names:
            return True
    if template_path:
        lower = template_path.lower()
        if "template" in lower and ("internal" in lower or "anthropic" in lower):
            return True
    return False


def _infer_layout_status(layouts: object) -> str:
    if not isinstance(layouts, dict) or not layouts:
        return "unresolved"
    roles = {key for key, value in layouts.items() if value}
    if {"cover", "blank", "ending"}.issubset(roles):
        return "resolved_high_confidence"
    if roles:
        return "partial"
    return "unresolved"


def _normalize_template(state: JsonDict, diagnostics: list[Diagnostic]) -> JsonDict:
    legacy_layouts = state.pop("template_layouts", None)
    raw_template = state.get("template")
    template_obj: JsonDict

    if isinstance(raw_template, dict):
        template_obj = cast(JsonDict, deepcopy(raw_template))
        if legacy_layouts and not template_obj.get("layouts"):
            template_obj["layouts"] = legacy_layouts
            diagnostics.append(diag("note", "LEGACY_TEMPLATE_LAYOUTS_MOVED", "Moved top-level template_layouts into template.layouts."))
    elif isinstance(raw_template, str):
        layouts = legacy_layouts if isinstance(legacy_layouts, dict) else None
        template_obj = {
            "enabled": True,
            "path": raw_template,
            "profile": "known_internal_common" if _is_known_profile(raw_template, layouts) else "generic",
            "layouts": layouts,
            "layout_status": _infer_layout_status(layouts),
        }
        diagnostics.append(diag("note", "LEGACY_TEMPLATE_FIELD_NORMALIZED", "Normalized legacy template string into template object form."))
    else:
        template_obj = _default_template()
        if legacy_layouts:
            diagnostics.append(diag("note", "LEGACY_TEMPLATE_LAYOUTS_IGNORED", "Discarded top-level template_layouts because template mode is disabled."))

    if not isinstance(template_obj.get("enabled"), bool):
        template_obj["enabled"] = bool(template_obj.get("enabled"))
    enabled = bool(template_obj.get("enabled"))
    template_obj.setdefault("path", None)
    template_obj.setdefault("profile", "generic")
    template_obj.setdefault("layouts", None)
    template_obj.setdefault("layout_status", _infer_layout_status(template_obj.get("layouts")))

    if not enabled:
        template_obj["path"] = None
        if template_obj.get("layouts") is None:
            template_obj["layout_status"] = "unresolved"

    if template_obj.get("profile") not in TEMPLATE_PROFILES:
        template_obj["profile"] = "known_internal_common" if _is_known_profile(cast(str | None, template_obj.get("path")), template_obj.get("layouts")) else "generic"

    if template_obj.get("layout_status") not in LAYOUT_STATUSES:
        template_obj["layout_status"] = _infer_layout_status(template_obj.get("layouts"))

    if enabled and template_obj.get("profile") == "generic" and _is_known_profile(cast(str | None, template_obj.get("path")), template_obj.get("layouts")):
        template_obj["profile"] = "known_internal_common"
        diagnostics.append(diag("note", "TEMPLATE_PROFILE_DETECTED", "Detected known_internal_common template profile from template metadata."))

    return template_obj


def _normalize_outline_and_ending(state: JsonDict, diagnostics: list[Diagnostic], blockers: list[Diagnostic]) -> None:
    outline = cast(list[object], state.get("outline") or [])
    normalized_outline: list[object] = []
    legacy_ending = False
    for entry in outline:
        if isinstance(entry, dict) and entry.get("section") == "_ending":
            legacy_ending = True
            continue
        normalized_outline.append(entry)
    if legacy_ending:
        diagnostics.append(diag("note", "LEGACY_ENDING_NORMALIZED", "Mapped legacy _ending outline section to ending_mode and removed it from authored outline."))
    state["outline"] = normalized_outline

    ending_mode = state.get("ending_mode")
    template = cast(JsonDict, state["template"])
    template_enabled = bool(template.get("enabled"))
    template_layouts = template.get("layouts")
    ending_layout_available = isinstance(template_layouts, dict) and bool(template_layouts.get("ending"))

    if ending_mode not in ENDING_MODES:
        if legacy_ending:
            if template_enabled and ending_layout_available:
                ending_mode = "template"
            elif not template_enabled:
                ending_mode = "generated"
            elif template_enabled:
                blockers.append(diag("blocker", "AMBIGUOUS_ENDING_MODE", "Legacy _ending is present, but the selected template has no resolved ending layout.", "Either resolve the template ending layout or choose ending_mode=generated/none."))
                ending_mode = "none"
            else:
                ending_mode = "none"
        else:
            ending_mode = "none"
    state["ending_mode"] = ending_mode


def _infer_slide_script(project_path: Path, slide: JsonDict) -> str | None:
    slide_id = slide.get("id")
    if not isinstance(slide_id, int):
        return None
    exact = project_path / "slides" / f"slide-{slide_id}.js"
    return str(Path("slides") / exact.name) if exact.exists() else None


def _infer_slide_pptx(project_path: Path, slide: JsonDict) -> str | None:
    slide_id = slide.get("id")
    if not isinstance(slide_id, int):
        return None
    exact = project_path / "slides" / f"slide-{slide_id}.pptx"
    return str(Path("slides") / exact.name) if exact.exists() else None


def _normalize_confirmed_slides(state: JsonDict, project_path: Path, diagnostics: list[Diagnostic], blockers: list[Diagnostic]) -> None:
    slides = cast(list[object], state.get("confirmed_slides") or [])
    normalized: list[JsonDict] = []
    for raw_slide in slides:
        if not isinstance(raw_slide, dict):
            blockers.append(diag("blocker", "INVALID_CONFIRMED_SLIDE", "Each confirmed slide entry must be an object."))
            continue
        slide = cast(JsonDict, deepcopy(raw_slide))
        if slide.get("confirmed") is None:
            slide["confirmed"] = True
            diagnostics.append(diag("note", "LEGACY_CONFIRMED_FLAG_INFERRED", f"Inferred confirmed=true for slide {slide.get('id', '?')}."))
        if slide.get("revision") is None:
            slide["revision"] = 1
            diagnostics.append(diag("note", "LEGACY_REVISION_INFERRED", f"Defaulted revision=1 for slide {slide.get('id', '?')}."))
        if not slide.get("script"):
            inferred = _infer_slide_script(project_path, slide)
            if inferred:
                slide["script"] = inferred
                diagnostics.append(diag("note", "LEGACY_SCRIPT_INFERRED", f"Inferred script path for slide {slide.get('id', '?')}: {inferred}."))
        if not slide.get("rendered_pptx"):
            inferred = _infer_slide_pptx(project_path, slide)
            if inferred:
                slide["rendered_pptx"] = inferred
                diagnostics.append(diag("note", "LEGACY_RENDERED_PPTX_INFERRED", f"Inferred rendered_pptx for slide {slide.get('id', '?')}: {inferred}."))
        normalized.append(slide)
    state["confirmed_slides"] = normalized


def _artifact_phase(project_path: Path, slide_id: int) -> tuple[str, JsonDict]:
    script = project_path / "slides" / f"slide-{slide_id}.js"
    pptx = project_path / "slides" / f"slide-{slide_id}.pptx"
    pdf = project_path / "slides" / f"slide-{slide_id}.pdf"
    qa = project_path / "output" / "qa" / f"slide-{slide_id}.json"
    artifacts: JsonDict = {
        "script": str(Path("slides") / script.name) if script.exists() else None,
        "rendered_pptx": str(Path("slides") / pptx.name) if pptx.exists() else None,
        "preview_pdf": str(Path("slides") / pdf.name) if pdf.exists() else None,
        "preview_images": [],
        "qa_report": str(Path("output") / "qa" / qa.name) if qa.exists() else None,
    }
    if qa.exists():
        phase = "confirm"
    elif pptx.exists():
        phase = "qa"
    elif script.exists():
        phase = "render"
    else:
        phase = "research"
    return phase, artifacts


def _todo_status_for_phase(todo_kind: str, phase: str) -> str:
    order = {kind: index for index, kind in enumerate(TODO_KINDS)}
    phase_kind = {
        "research": "research",
        "propose": "propose",
        "discuss": "discuss",
        "generate": "generate",
        "render": "render",
        "qa": "qa",
        "confirm": "confirm_commit",
        "committed": "confirm_commit",
        "revise": "generate",
    }[phase]
    current = order[phase_kind]
    item = order[todo_kind]
    if item < current:
        return "completed"
    if item == current:
        return "in_progress"
    return "pending"


def _build_default_todos(slide_id: int, phase: str) -> list[JsonDict]:
    todos: list[JsonDict] = []
    for idx, kind in enumerate(TODO_KINDS):
        blocked_by = [] if idx == 0 else [f"slide-{slide_id}-{TODO_KINDS[idx - 1].replace('_', '-')}"]
        todos.append(
            {
                "id": f"slide-{slide_id}-{kind.replace('_', '-')}",
                "slide_id": slide_id,
                "kind": kind,
                "status": _todo_status_for_phase(kind, phase),
                "blocked_by": blocked_by,
            }
        )
    return todos


def _reconstruct_workflow(state: JsonDict, project_path: Path, diagnostics: list[Diagnostic]) -> JsonDict:
    current_slide = cast(int, state.get("current_slide") or 0)
    workflow = _default_workflow(current_slide)
    if current_slide <= 0 or state.get("status") in {"initialized", "outline_confirmed"}:
        return workflow

    phase, artifacts = _artifact_phase(project_path, current_slide)
    workflow["todos"] = _build_default_todos(current_slide, phase)
    todo_id = next((str(todo["id"]) for todo in cast(list[JsonDict], workflow["todos"]) if todo["status"] == "in_progress"), "")
    workflow["resume"] = {
        "source": "todo",
        "todo_id": todo_id,
        "message": f"Resume slide {current_slide} from {phase}.",
    }
    workflow["artifacts"] = {f"slide-{current_slide}": artifacts}
    workflow["wip"] = {
        "slide_id": current_slide,
        "title": f"Slide {current_slide}",
        "phase": phase,
        "iteration": 1,
        "proposal": {},
        "open_questions": [],
        "pending_research": [],
        "user_feedback": [],
        "resolved_feedback": [],
        "last_checkpoint": f"reconstructed_{phase}",
    }
    diagnostics.append(diag("note", "WORKFLOW_RECONSTRUCTED", f"Reconstructed workflow.json in memory for slide {current_slide}."))
    return workflow


def normalize_project(project_path: Path, raw_state: JsonDict, raw_decisions: JsonDict | None, raw_workflow: JsonDict | None) -> dict[str, object]:
    diagnostics: list[Diagnostic] = []
    blockers: list[Diagnostic] = []
    state = cast(JsonDict, deepcopy(raw_state))
    decisions = cast(JsonDict, deepcopy(raw_decisions or _default_decisions()))

    if raw_decisions is None:
        diagnostics.append(diag("warning", "MISSING_DECISIONS_FILE", "decisions.json is missing; using an empty decisions log in memory."))

    if state.get("version") is None:
        state["version"] = 2
        diagnostics.append(diag("note", "LEGACY_STATE_VERSION_INFERRED", "Added default state schema version 2 in memory."))

    state.setdefault("last_modified", state.get("created") or "")
    state.setdefault("theme", {})
    state.setdefault("outline", [])
    state.setdefault("confirmed_slides", [])
    state.setdefault("status", "initialized")
    state.setdefault("current_slide", 0)
    state["template"] = _normalize_template(state, diagnostics)
    _normalize_outline_and_ending(state, diagnostics, blockers)
    _normalize_confirmed_slides(state, project_path, diagnostics, blockers)

    workflow = cast(JsonDict, deepcopy(raw_workflow)) if raw_workflow is not None else _reconstruct_workflow(state, project_path, diagnostics)
    if raw_workflow is None and state.get("status") == "in_progress" and cast(int, state.get("current_slide") or 0) > 0:
        diagnostics.append(diag("warning", "MISSING_WORKFLOW_FILE", "workflow.json is missing; reconstructed a minimal workflow in memory."))
    workflow.setdefault("version", 1)
    workflow.setdefault("current_slide_id", cast(int, state.get("current_slide") or 0))
    workflow.setdefault("resume", {"source": "todo", "todo_id": "", "message": "Start the first incomplete todo."})
    workflow.setdefault("wip", None)
    workflow.setdefault("todos", [])
    workflow.setdefault("delegations", [])
    workflow.setdefault("artifacts", {})
    workflow.setdefault("history", [])

    return {
        "state": state,
        "workflow": workflow,
        "decisions": decisions,
        "notes": [entry for entry in diagnostics if entry["severity"] == "note"],
        "warnings": [entry for entry in diagnostics if entry["severity"] == "warning"],
        "blockers": blockers,
        "repairs": [],
    }


def _path_exists(project_path: Path, relative_path: object) -> bool:
    return isinstance(relative_path, str) and (project_path / relative_path).exists()


def _is_stale_artifact(project_path: Path, source_path: object, artifact_path: object) -> bool:
    if not isinstance(source_path, str) or not isinstance(artifact_path, str):
        return False
    source = project_path / source_path
    artifact = project_path / artifact_path
    if not source.exists() or not artifact.exists():
        return False
    return source.stat().st_mtime > artifact.stat().st_mtime


def _validate_state(bundle: dict[str, object], project_path: Path, diagnostics: list[Diagnostic]) -> None:
    state = cast(JsonDict, bundle["state"])
    required = ["version", "title", "created", "last_modified", "language", "audience", "status", "current_slide", "ending_mode", "template", "theme", "outline", "confirmed_slides"]
    for key in required:
        if key not in state:
            diagnostics.append(diag("blocker", "STATE_MISSING_FIELD", f"state.json is missing required field '{key}'."))

    if state.get("language") not in LANGUAGES:
        diagnostics.append(diag("blocker", "STATE_INVALID_LANGUAGE", "language must be one of zh-CN or en."))
    if state.get("audience") not in AUDIENCES:
        diagnostics.append(diag("blocker", "STATE_INVALID_AUDIENCE", "audience has an unsupported value."))
    if state.get("status") not in STATE_STATUSES:
        diagnostics.append(diag("blocker", "STATE_INVALID_STATUS", "status has an unsupported value."))
    if state.get("ending_mode") not in ENDING_MODES:
        diagnostics.append(diag("blocker", "STATE_INVALID_ENDING_MODE", "ending_mode must be one of none/generated/template."))

    template = cast(JsonDict, state.get("template") or {})
    if template.get("profile") not in TEMPLATE_PROFILES:
        diagnostics.append(diag("blocker", "TEMPLATE_INVALID_PROFILE", "template.profile has an unsupported value."))
    if template.get("layout_status") not in LAYOUT_STATUSES:
        diagnostics.append(diag("blocker", "TEMPLATE_INVALID_LAYOUT_STATUS", "template.layout_status has an unsupported value."))
    if bool(template.get("enabled")) and not _path_exists(project_path, template.get("path")):
        diagnostics.append(diag("blocker", "TEMPLATE_PATH_MISSING", "Selected template path does not exist.", "Select a valid template path or disable template mode."))
    if state.get("ending_mode") == "template" and not bool(template.get("enabled")):
        diagnostics.append(diag("blocker", "ENDING_TEMPLATE_MODE_REQUIRES_TEMPLATE", "ending_mode=template requires template.enabled=true."))

    seen_ids: set[int] = set()
    for raw_slide in cast(list[object], state.get("confirmed_slides") or []):
        if not isinstance(raw_slide, dict):
            diagnostics.append(diag("blocker", "CONFIRMED_SLIDE_INVALID", "Each confirmed slide must be an object."))
            continue
        slide = cast(JsonDict, raw_slide)
        slide_id = slide.get("id")
        if not isinstance(slide_id, int):
            diagnostics.append(diag("blocker", "CONFIRMED_SLIDE_ID_INVALID", "Confirmed slides must have integer ids."))
            continue
        if slide_id in seen_ids:
            diagnostics.append(diag("blocker", "CONFIRMED_SLIDE_DUPLICATE_ID", f"Duplicate confirmed slide id {slide_id}."))
        seen_ids.add(slide_id)
        for field in ("title", "type", "script", "rendered_pptx", "confirmed", "confirmed_at"):
            if slide.get(field) in (None, ""):
                diagnostics.append(diag("blocker", "CONFIRMED_SLIDE_MISSING_FIELD", f"Confirmed slide {slide_id} is missing compile-critical field '{field}'."))
        if slide.get("confirmed") is not True:
            diagnostics.append(diag("blocker", "CONFIRMED_SLIDE_FLAG_INVALID", f"Confirmed slide {slide_id} must set confirmed=true."))
        if not _path_exists(project_path, slide.get("script")):
            diagnostics.append(diag("blocker", "ARTIFACT_SCRIPT_MISSING", f"Confirmed slide {slide_id} references missing script {slide.get('script')}.", f"Restore or regenerate {slide.get('script')}."))
        if not _path_exists(project_path, slide.get("rendered_pptx")):
            diagnostics.append(diag("blocker", "ARTIFACT_RENDERED_PPTX_MISSING", f"Confirmed slide {slide_id} references missing rendered artifact {slide.get('rendered_pptx')}.", f"Rerun render for slide {slide_id}."))
        if _is_stale_artifact(project_path, slide.get("script"), slide.get("rendered_pptx")):
            diagnostics.append(
                diag(
                    "blocker",
                    "ARTIFACT_RENDERED_PPTX_STALE",
                    f"Confirmed slide {slide_id} has a script newer than its committed rendered artifact {slide.get('rendered_pptx')}.",
                    f"Rerun render for slide {slide_id} so compile uses artifacts consistent with the current script.",
                )
            )
        for field in ("summary", "sources", "research_file", "revision"):
            if slide.get(field) in (None, ""):
                diagnostics.append(diag("warning", "CONFIRMED_SLIDE_METADATA_GAP", f"Confirmed slide {slide_id} is missing workflow-quality field '{field}'."))
        if isinstance(slide.get("research_file"), str) and not _path_exists(project_path, slide.get("research_file")):
            diagnostics.append(diag("warning", "RESEARCH_FILE_MISSING", f"Research file for slide {slide_id} does not exist at {slide.get('research_file')}"))


def _validate_workflow(bundle: dict[str, object], diagnostics: list[Diagnostic]) -> None:
    state = cast(JsonDict, bundle["state"])
    workflow = cast(JsonDict, bundle["workflow"])
    current_slide_id = workflow.get("current_slide_id")
    if not isinstance(current_slide_id, int):
        diagnostics.append(diag("blocker", "WORKFLOW_INVALID_CURRENT_SLIDE", "workflow.current_slide_id must be an integer."))
    wip = workflow.get("wip")
    if wip is not None:
        if not isinstance(wip, dict):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_WIP", "workflow.wip must be an object or null."))
        else:
            phase = wip.get("phase")
            if phase not in WORKFLOW_PHASES:
                diagnostics.append(diag("blocker", "WORKFLOW_INVALID_PHASE", "workflow.wip.phase has an unsupported value."))
            if wip.get("slide_id") != current_slide_id:
                diagnostics.append(diag("blocker", "WORKFLOW_WIP_SLIDE_MISMATCH", "workflow.wip.slide_id must match workflow.current_slide_id."))

    todos = cast(list[object], workflow.get("todos") or [])
    active_todos = 0
    todo_ids: set[str] = set()
    for raw_todo in todos:
        if not isinstance(raw_todo, dict):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_TODO", "Each workflow todo must be an object."))
            continue
        todo = cast(JsonDict, raw_todo)
        todo_id = todo.get("id")
        if not isinstance(todo_id, str):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_TODO_ID", "Workflow todos must have string ids."))
            continue
        if todo_id in todo_ids:
            diagnostics.append(diag("blocker", "WORKFLOW_DUPLICATE_TODO_ID", f"Duplicate todo id {todo_id}."))
        todo_ids.add(todo_id)
        if todo.get("kind") not in TODO_KINDS:
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_TODO_KIND", f"Todo {todo_id} has unsupported kind {todo.get('kind')}."))
        if todo.get("status") not in TODO_STATUSES:
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_TODO_STATUS", f"Todo {todo_id} has unsupported status {todo.get('status')}."))
        if todo.get("status") == "in_progress":
            active_todos += 1
    if active_todos > 1:
        diagnostics.append(diag("blocker", "WORKFLOW_MULTIPLE_ACTIVE_TODOS", "Only one workflow todo may be in progress at a time."))

    resume = cast(JsonDict, workflow.get("resume") or {})
    todo_id = resume.get("todo_id")
    if isinstance(todo_id, str) and todo_id:
        matching = [cast(JsonDict, todo) for todo in todos if isinstance(todo, dict) and todo.get("id") == todo_id]
        if not matching or matching[0].get("status") == "completed":
            diagnostics.append(diag("warning", "WORKFLOW_STALE_RESUME_POINTER", "workflow.resume points to a missing or completed todo."))

    if state.get("status") == "in_progress" and cast(int, state.get("current_slide") or 0) > 0 and not todos:
        diagnostics.append(diag("warning", "WORKFLOW_EMPTY_ACTIVE_TODOS", "Project is in progress but workflow has no active todo chain."))

    delegations = cast(list[object], workflow.get("delegations") or [])
    delegation_ids: set[str] = set()
    for raw_item in delegations:
        if not isinstance(raw_item, dict):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_DELEGATION", "Each delegation must be an object."))
            continue
        item = cast(JsonDict, raw_item)
        delegation_id = item.get("id")
        if not isinstance(delegation_id, str):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_DELEGATION_ID", "Delegations must have string ids."))
            continue
        if delegation_id in delegation_ids:
            diagnostics.append(diag("blocker", "WORKFLOW_DUPLICATE_DELEGATION_ID", f"Duplicate delegation id {delegation_id}."))
        delegation_ids.add(delegation_id)
        for field in ("slide_id", "kind", "status", "agent", "skills", "spec_version", "spec_snapshot", "expected_outputs"):
            if item.get(field) is None:
                diagnostics.append(diag("warning", "WORKFLOW_DELEGATION_FIELD_GAP", f"Delegation {delegation_id} is missing recommended field '{field}'."))

    artifacts = workflow.get("artifacts")
    if not isinstance(artifacts, dict):
        diagnostics.append(diag("blocker", "WORKFLOW_INVALID_ARTIFACTS", "workflow.artifacts must be an object."))
        return

    if isinstance(current_slide_id, int):
        current_artifacts = artifacts.get(f"slide-{current_slide_id}")
        if current_artifacts is not None and not isinstance(current_artifacts, dict):
            diagnostics.append(diag("blocker", "WORKFLOW_INVALID_SLIDE_ARTIFACTS", f"workflow.artifacts['slide-{current_slide_id}'] must be an object."))
        elif isinstance(current_artifacts, dict):
            if current_artifacts.get("rendered_pptx") and not current_artifacts.get("script"):
                diagnostics.append(diag("warning", "WORKFLOW_ARTIFACT_CHAIN_INCOMPLETE", f"workflow.artifacts['slide-{current_slide_id}'] has rendered_pptx without script path."))
            if current_artifacts.get("qa_report") and not current_artifacts.get("rendered_pptx"):
                diagnostics.append(diag("warning", "WORKFLOW_ARTIFACT_CHAIN_INCOMPLETE", f"workflow.artifacts['slide-{current_slide_id}'] has qa_report without rendered_pptx path."))


def repair_bundle(bundle: dict[str, object], project_path: Path) -> dict[str, object]:
    repairs = cast(list[Diagnostic], bundle.get("repairs") or [])
    diagnostics = cast(list[Diagnostic], bundle.get("warnings") or [])
    workflow = cast(JsonDict, bundle["workflow"])
    todos = [cast(JsonDict, todo) for todo in cast(list[object], workflow.get("todos") or []) if isinstance(todo, dict)]
    resume = cast(JsonDict, workflow.get("resume") or {})
    todo_id = resume.get("todo_id")
    if isinstance(todo_id, str) and todo_id:
        matching = [todo for todo in todos if todo.get("id") == todo_id]
        if matching and matching[0].get("status") == "completed":
            next_todo = next((todo for todo in todos if todo.get("status") in {"in_progress", "pending"}), None)
            if next_todo is not None:
                workflow["resume"] = {
                    "source": "todo",
                    "todo_id": next_todo["id"],
                    "message": f"Resume from {next_todo['kind']}",
                }
                repairs.append(diag("note", "REPAIRED_RESUME_POINTER", f"Reset workflow.resume to {next_todo['id']}."))

    wip = workflow.get("wip")
    if isinstance(wip, dict):
        slide_id = wip.get("slide_id")
        if isinstance(slide_id, int):
            phase = wip.get("phase")
            phase_from_artifacts, artifacts = _artifact_phase(project_path, slide_id)
            if phase == "qa" and artifacts.get("rendered_pptx") is None:
                wip["phase"] = "render"
                repairs.append(diag("note", "REPAIRED_PHASE_ROLLBACK", f"Rolled slide {slide_id} back from qa to render because rendered_pptx is missing."))
            elif phase == "confirm" and artifacts.get("qa_report") is None:
                wip["phase"] = phase_from_artifacts
                repairs.append(diag("note", "REPAIRED_PHASE_ROLLBACK", f"Rolled slide {slide_id} back to {phase_from_artifacts} because confirm prerequisites are missing."))

    bundle["repairs"] = repairs
    bundle["warnings"] = diagnostics
    return bundle


def validate_bundle(bundle: dict[str, object], project_path: Path, mode: str = "general") -> dict[str, object]:
    diagnostics: list[Diagnostic] = []
    _validate_state(bundle, project_path, diagnostics)
    _validate_workflow(bundle, diagnostics)

    state = cast(JsonDict, bundle["state"])
    template = cast(JsonDict, state["template"])
    if mode == "compile_js":
        if bool(template.get("enabled")):
            diagnostics.append(diag("blocker", "COMPILE_MODE_MISMATCH", "Template-enabled projects must use compile_deck.py."))
        if state.get("ending_mode") == "template":
            diagnostics.append(diag("blocker", "COMPILE_JS_INVALID_ENDING_MODE", "ending_mode=template is not compatible with compile_deck.js."))
    if mode == "compile_py":
        if not bool(template.get("enabled")):
            diagnostics.append(diag("blocker", "COMPILE_MODE_MISMATCH", "Template compilation requires template.enabled=true."))
        if state.get("ending_mode") == "template":
            layouts = cast(JsonDict | None, template.get("layouts"))
            if not isinstance(layouts, dict) or not layouts.get("ending"):
                diagnostics.append(diag("blocker", "TEMPLATE_ENDING_LAYOUT_MISSING", "ending_mode=template requires a resolved ending layout."))

    warnings = cast(list[Diagnostic], bundle.get("warnings") or [])
    notes = cast(list[Diagnostic], bundle.get("notes") or [])
    repairs = cast(list[Diagnostic], bundle.get("repairs") or [])
    blockers = cast(list[Diagnostic], bundle.get("blockers") or [])
    for item in diagnostics:
        if item["severity"] == "blocker":
            blockers.append(item)
        elif item["severity"] == "warning":
            warnings.append(item)
        else:
            notes.append(item)

    workflow = cast(JsonDict, bundle["workflow"])
    wip = workflow.get("wip")
    if isinstance(wip, dict):
        slide_id = wip.get("slide_id")
        phase = wip.get("phase")
        confirmed_ids = {cast(JsonDict, slide).get("id") for slide in cast(list[object], state.get("confirmed_slides") or []) if isinstance(slide, dict)}
        if slide_id in confirmed_ids and phase in ACTIVE_PHASES:
            warnings.append(diag("warning", "REVISION_IN_PROGRESS", f"Slide {slide_id} has an in-progress revision; compile will use the last committed version."))
        elif isinstance(slide_id, int) and slide_id not in confirmed_ids and phase in ACTIVE_PHASES and mode.startswith("compile"):
            warnings.append(diag("warning", "UNCONFIRMED_SLIDE_EXCLUDED", f"Slide {slide_id} is still in progress and will not be included in the final deck."))

    bundle["notes"] = notes
    bundle["warnings"] = warnings
    bundle["blockers"] = blockers
    bundle["repairs"] = repairs
    return bundle


def build_compile_plan(bundle: dict[str, object], mode: str) -> dict[str, object]:
    state = cast(JsonDict, bundle["state"])
    slides = [cast(JsonDict, slide) for slide in cast(list[object], state.get("confirmed_slides") or []) if isinstance(slide, dict)]
    slides.sort(key=lambda slide: cast(int, slide.get("id") or 0))
    ending_mode = cast(str, state.get("ending_mode") or "none")
    ending_action = "none"
    if ending_mode == "generated":
        ending_action = "append_generated_ending"
    elif ending_mode == "template":
        ending_action = "append_template_ending"

    return {
        "mode": mode,
        "slides": slides,
        "ending": {"mode": ending_mode, "action": ending_action},
        "notes": bundle["notes"],
        "warnings": bundle["warnings"],
        "blockers": bundle["blockers"],
        "repairs": bundle["repairs"],
        "state": state,
        "workflow": bundle["workflow"],
    }


def workflow_artifact_key(slide_id: int) -> str:
    return f"slide-{slide_id}"


def get_workflow_artifacts(workflow: JsonDict, slide_id: int) -> JsonDict:
    artifacts = cast(JsonDict, workflow.setdefault("artifacts", {}))
    key = workflow_artifact_key(slide_id)
    current = artifacts.get(key)
    if not isinstance(current, dict):
        current = {
            "script": None,
            "rendered_pptx": None,
            "preview_pdf": None,
            "preview_images": [],
            "qa_report": None,
        }
        artifacts[key] = current
    return cast(JsonDict, current)


def slide_ready_to_commit(project_path: str | Path, workflow: JsonDict, slide_id: int) -> tuple[bool, str | None]:
    artifacts = get_workflow_artifacts(workflow, slide_id)
    qa_report = artifacts.get("qa_report")
    if not isinstance(qa_report, str):
        return False, f"slide {slide_id} is missing a qa_report artifact"
    qa_path = Path(project_path) / qa_report
    if not qa_path.exists():
        return False, f"slide {slide_id} qa_report does not exist at {qa_report}"

    todos = cast(list[object], workflow.get("todos") or [])
    qa_todo = next((cast(JsonDict, todo) for todo in todos if isinstance(todo, dict) and todo.get("slide_id") == slide_id and todo.get("kind") == "qa"), None)
    confirm_todo = next((cast(JsonDict, todo) for todo in todos if isinstance(todo, dict) and todo.get("slide_id") == slide_id and todo.get("kind") == "confirm_commit"), None)
    if qa_todo is None or qa_todo.get("status") != "completed":
        return False, f"slide {slide_id} has not completed QA"
    if confirm_todo is not None and confirm_todo.get("status") not in {"in_progress", "completed"}:
        return False, f"slide {slide_id} is not yet in confirm_commit"

    wip = workflow.get("wip")
    if isinstance(wip, dict) and wip.get("slide_id") == slide_id and wip.get("phase") not in {"confirm", "committed"}:
        return False, f"slide {slide_id} is in phase '{wip.get('phase')}' instead of confirm/committed"
    return True, None


def update_todo_statuses(workflow: JsonDict, slide_id: int, status_by_kind: dict[str, str]) -> None:
    todos = cast(list[object], workflow.get("todos") or [])
    for raw_todo in todos:
        if not isinstance(raw_todo, dict):
            continue
        todo = cast(JsonDict, raw_todo)
        if todo.get("slide_id") != slide_id:
            continue
        kind = todo.get("kind")
        if isinstance(kind, str) and kind in status_by_kind:
            todo["status"] = status_by_kind[kind]


def set_resume(workflow: JsonDict, todo_id: str, message: str) -> None:
    workflow["resume"] = {
        "source": "todo",
        "todo_id": todo_id,
        "message": message,
    }


def record_render_completion(workflow: JsonDict, slide_id: int, slide_name: str) -> None:
    artifacts = get_workflow_artifacts(workflow, slide_id)
    artifacts["script"] = str(Path("slides") / f"{slide_name}.js")
    artifacts["rendered_pptx"] = str(Path("slides") / f"{slide_name}.pptx")

    wip = workflow.get("wip")
    if isinstance(wip, dict) and wip.get("slide_id") == slide_id:
        phase = wip.get("phase")
        if phase in {"generate", "render", "revise"}:
            wip["phase"] = "qa"
            wip["last_checkpoint"] = "render_complete"

    update_todo_statuses(
        workflow,
        slide_id,
        {
            "generate": "completed",
            "render": "completed",
            "qa": "in_progress",
            "confirm_commit": "pending",
        },
    )
    set_resume(workflow, f"slide-{slide_id}-qa", f"Run QA for slide {slide_id} before confirmation.")


def record_qa_result(
    workflow: JsonDict,
    slide_id: int,
    *,
    qa_report: str,
    preview_pdf: str | None = None,
    preview_images: list[str] | None = None,
    passed: bool,
) -> None:
    artifacts = get_workflow_artifacts(workflow, slide_id)
    artifacts["qa_report"] = qa_report
    if preview_pdf is not None:
        artifacts["preview_pdf"] = preview_pdf
    if preview_images is not None:
        artifacts["preview_images"] = preview_images

    wip = workflow.get("wip")
    if isinstance(wip, dict) and wip.get("slide_id") == slide_id:
        wip["phase"] = "confirm" if passed else "qa"
        wip["last_checkpoint"] = "qa_passed" if passed else "qa_failed"

    if passed:
        update_todo_statuses(
            workflow,
            slide_id,
            {
                "render": "completed",
                "qa": "completed",
                "confirm_commit": "in_progress",
            },
        )
        set_resume(workflow, f"slide-{slide_id}-confirm-commit", f"Request confirmation for slide {slide_id} and commit it if approved.")
    else:
        update_todo_statuses(
            workflow,
            slide_id,
            {
                "render": "completed",
                "qa": "in_progress",
                "confirm_commit": "pending",
            },
        )
        set_resume(workflow, f"slide-{slide_id}-qa", f"Review QA findings for slide {slide_id} and rerun QA after fixes.")


def record_delegation(
    workflow: JsonDict,
    *,
    delegation_id: str,
    slide_id: int,
    kind: str,
    status: str,
    agent: str,
    skills: list[str],
    spec_version: int,
    spec_snapshot: JsonDict,
    expected_outputs: list[str],
    task_ref: str | None = None,
    session_ref: str | None = None,
    produced_outputs: list[str] | None = None,
    retry_count: int = 0,
    last_error: str | None = None,
) -> None:
    delegations = cast(list[object], workflow.setdefault("delegations", []))
    existing = next((cast(JsonDict, item) for item in delegations if isinstance(item, dict) and item.get("id") == delegation_id), None)
    record: JsonDict = existing if existing is not None else {}
    record.update(
        {
            "id": delegation_id,
            "slide_id": slide_id,
            "kind": kind,
            "status": status,
            "agent": agent,
            "skills": skills,
            "spec_version": spec_version,
            "spec_snapshot": spec_snapshot,
            "expected_outputs": expected_outputs,
            "task_ref": task_ref,
            "session_ref": session_ref,
            "produced_outputs": produced_outputs or [],
            "retry_count": retry_count,
            "last_error": last_error,
        }
    )
    if existing is None:
        delegations.append(record)


def ensure_slide_workflow(workflow: JsonDict, slide_id: int, *, title: str | None = None, phase: str = "research") -> None:
    todos = cast(list[object], workflow.setdefault("todos", []))
    existing = [cast(JsonDict, todo) for todo in todos if isinstance(todo, dict) and todo.get("slide_id") == slide_id]
    if not existing:
        todos.extend(_build_default_todos(slide_id, phase))
    else:
        update_todo_statuses(
            workflow,
            slide_id,
            {kind: _todo_status_for_phase(kind, phase) for kind in TODO_KINDS},
        )

    workflow["current_slide_id"] = slide_id
    workflow["wip"] = {
        "slide_id": slide_id,
        "title": title or f"Slide {slide_id}",
        "phase": phase,
        "iteration": 1,
        "proposal": {},
        "open_questions": [],
        "pending_research": [],
        "user_feedback": [],
        "resolved_feedback": [],
        "last_checkpoint": f"seeded_{phase}",
    }
    set_resume(workflow, f"slide-{slide_id}-research", f"Start slide {slide_id} with research.")


def outline_title_for_slide(state: JsonDict, slide_id: int) -> str | None:
    remaining = slide_id
    outline = cast(list[object], state.get("outline") or [])
    for entry in outline:
        if not isinstance(entry, dict):
            continue
        slides = entry.get("slides")
        if not isinstance(slides, list):
            continue
        for slide in slides:
            title: str | None = None
            if isinstance(slide, str):
                title = slide
            elif isinstance(slide, dict):
                for key in ("title", "name", "slide", "label"):
                    value = slide.get(key)
                    if isinstance(value, str) and value:
                        title = value
                        break
            if remaining == 1 and title is not None:
                return title
            if title is not None:
                remaining -= 1
    return None


def persist_workflow(project_path: str | Path, workflow: JsonDict) -> None:
    write_json(Path(project_path) / "workflow.json", workflow)


def persist_state(project_path: str | Path, state: JsonDict) -> None:
    write_json(Path(project_path) / "state.json", state)


def commit_confirmed_slide(
    project_path: str | Path,
    state: JsonDict,
    workflow: JsonDict,
    slide_id: int,
    *,
    title: str,
    slide_type: str,
    summary: str,
    sources: list[str],
    research_file: str | None,
    confirmed_at: str,
) -> None:
    ready, reason = slide_ready_to_commit(project_path, workflow, slide_id)
    if not ready:
        raise ValueError(f"cannot commit slide {slide_id}: {reason}")

    artifacts = get_workflow_artifacts(workflow, slide_id)
    script = artifacts.get("script")
    rendered_pptx = artifacts.get("rendered_pptx")
    if not isinstance(script, str) or not isinstance(rendered_pptx, str):
        raise ValueError(f"slide {slide_id} is missing script/rendered_pptx artifacts")

    confirmed_slides = cast(list[object], state.setdefault("confirmed_slides", []))
    existing = next((cast(JsonDict, item) for item in confirmed_slides if isinstance(item, dict) and item.get("id") == slide_id), None)
    revision = 1
    if existing is not None:
        prior_revision = existing.get("revision")
        revision = prior_revision + 1 if isinstance(prior_revision, int) else 2

    slide_record: JsonDict = {
        "id": slide_id,
        "title": title,
        "type": slide_type,
        "script": script,
        "rendered_pptx": rendered_pptx,
        "summary": summary,
        "confirmed": True,
        "confirmed_at": confirmed_at,
        "sources": sources,
        "research_file": research_file,
        "revision": revision,
    }

    if existing is None:
        confirmed_slides.append(slide_record)
    else:
        existing.clear()
        existing.update(slide_record)

    confirmed_ids = sorted(
        cast(int, cast(JsonDict, item).get("id"))
        for item in confirmed_slides
        if isinstance(item, dict) and isinstance(cast(JsonDict, item).get("id"), int)
    )
    previous_current_slide = state.get("current_slide")
    next_slide = slide_id + 1
    if existing is not None and isinstance(previous_current_slide, int) and previous_current_slide > slide_id:
        next_slide = previous_current_slide
    elif confirmed_ids:
        next_slide = max(confirmed_ids) + 1

    state["current_slide"] = next_slide
    state["status"] = "in_progress"
    state["last_modified"] = confirmed_at

    update_todo_statuses(
        workflow,
        slide_id,
        {
            "render": "completed",
            "qa": "completed",
            "confirm_commit": "completed",
        },
    )

    history = cast(list[object], workflow.setdefault("history", []))
    history_entry = next((cast(JsonDict, item) for item in history if isinstance(item, dict) and item.get("slide_id") == slide_id), None)
    artifact_summary: JsonDict = {
        "script": script,
        "rendered_pptx": rendered_pptx,
    }
    delegation_ids = [
        cast(str, cast(JsonDict, item).get("id"))
        for item in cast(list[object], workflow.get("delegations") or [])
        if isinstance(item, dict) and item.get("slide_id") == slide_id and isinstance(item.get("id"), str)
    ]
    history_record: JsonDict = {
        "slide_id": slide_id,
        "final_phase": "committed",
        "completed_at": confirmed_at,
        "delegation_ids": delegation_ids,
        "artifact_summary": artifact_summary,
    }
    if history_entry is None:
        history.append(history_record)
    else:
        history_entry.clear()
        history_entry.update(history_record)

    wip = workflow.get("wip")
    if isinstance(wip, dict) and wip.get("slide_id") == slide_id:
        wip["phase"] = "committed"
        wip["last_checkpoint"] = "confirmed_commit"

    next_title = outline_title_for_slide(state, next_slide)
    if next_title is not None:
        ensure_slide_workflow(workflow, next_slide, title=next_title, phase="research")
    else:
        workflow["current_slide_id"] = next_slide
        set_resume(workflow, "", f"Start slide {next_slide} with research.")
        workflow["wip"] = None


def prepare_project(project_path: str | Path, mode: str = "general") -> dict[str, object]:
    project_dir = Path(project_path)
    raw_state = load_json(project_dir / "state.json", required=True)
    raw_decisions = load_json(project_dir / "decisions.json", required=False)
    raw_workflow = load_json(project_dir / "workflow.json", required=False)
    bundle = normalize_project(project_dir, cast(JsonDict, raw_state), raw_decisions, raw_workflow)
    bundle = repair_bundle(bundle, project_dir)
    bundle = validate_bundle(bundle, project_dir, mode=mode)
    return build_compile_plan(bundle, mode) if mode.startswith("compile") else bundle


def load_mutable_project(project_path: str | Path, mode: str = "general") -> dict[str, object]:
    result = prepare_project(project_path, mode=mode)
    blockers = cast(list[dict[str, str]], result.get("blockers") or [])
    if blockers:
        messages = []
        for entry in blockers:
            message = f"[{entry.get('code', 'UNKNOWN')}] {entry.get('message', '')}"
            action = entry.get("action")
            if action:
                message = f"{message}\n  Action: {action}"
            messages.append(message)
        raise ValueError("\n".join(messages))
    return result
