import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

APPS_FILE = Path("data/applications.json")
AUDIT_FILE = Path("data/audit_log.json")

WORKFLOW_STAGES = [
    "Submitted",
    "AI Screened",
    "HoD Reviewed",
    "HR Verified",
    "Committee Ready",
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def log_audit_event(actor_role: str, action: str, app_id: str, details: str = "") -> None:
    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    logs = get_audit_logs()
    logs.append({
        "timestamp": _now_iso(),
        "app_id": app_id,
        "actor_role": actor_role,
        "action": action,
        "details": details,
    })
    AUDIT_FILE.write_text(json.dumps(logs, indent=2), encoding="utf-8")


def get_audit_logs() -> List[Dict]:
    if not AUDIT_FILE.exists():
        return []
    return json.loads(AUDIT_FILE.read_text(encoding="utf-8"))


def get_applications() -> List[Dict]:
    if not APPS_FILE.exists():
        return []
    return json.loads(APPS_FILE.read_text(encoding="utf-8"))


def save_application(app_record: Dict) -> None:
    APPS_FILE.parent.mkdir(parents=True, exist_ok=True)
    apps = get_applications()
    apps.append(app_record)
    APPS_FILE.write_text(json.dumps(apps, indent=2), encoding="utf-8")
    log_audit_event(
        actor_role="Applicant",
        action="Application Submitted & AI Pre-Screened",
        app_id=app_record["app_id"],
        details=f"{app_record['applicant_name']} ({app_record['institution']}: {app_record['current_rank']} -> {app_record['target_rank']})",
    )


def update_application_stage(app_id: str, new_stage: str, actor_role: str, note: str) -> None:
    apps = get_applications()
    for app in apps:
        if app["app_id"] == app_id:
            app["stage"] = new_stage
            app.setdefault("notes", []).append({
                "timestamp": _now_iso(),
                "role": actor_role,
                "note": note,
            })
            break
    APPS_FILE.write_text(json.dumps(apps, indent=2), encoding="utf-8")
    log_audit_event(actor_role=actor_role, action=f"Moved to {new_stage}", app_id=app_id, details=note)