
from sqlalchemy.orm import Session

from app.database.models import ResearchReport


def save_report(
    db: Session,
    report_data: dict,
    user_id: int,
) -> ResearchReport:

    if not isinstance(report_data, dict):
        raise ValueError("Report data must be a dictionary.")

    for field in ("business_name", "website", "description"):
        value = report_data.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid required field: {field}")

    findings = report_data.get("findings", [])

    if not isinstance(findings, list):
        raise ValueError("Findings must be a list.")

    pages = report_data.get("pages_researched", 0)

    if (
        not isinstance(pages, int)
        or isinstance(pages, bool)
        or pages < 0
    ):
        raise ValueError("Invalid pages_researched value.")

    report = ResearchReport(
        user_id=user_id,
        business_name=report_data["business_name"].strip(),
        website=report_data["website"].strip(),
        business_description=report_data["description"].strip(),
        business_summary=report_data.get("business_summary"),
        findings=findings,
        lead_score=report_data.get("lead_score"),
        outreach=report_data.get("outreach"),
        pages_researched=pages,
    )

    try:
        db.add(report)
        db.commit()
        db.refresh(report)
        return report
    except Exception:
        db.rollback()
        raise


def get_all_reports(
    db: Session,
    user_id: int,
) -> list[ResearchReport]:

    return (
        db.query(ResearchReport)
        .filter(ResearchReport.user_id == user_id)
        .order_by(ResearchReport.created_at.desc())
        .all()
    )


def get_report_by_id(
    db: Session,
    report_id: int,
    user_id: int,
) -> ResearchReport | None:

    return (
        db.query(ResearchReport)
        .filter(
            ResearchReport.id == report_id,
            ResearchReport.user_id == user_id,
        )
        .first()
    )


def delete_report_by_id(
    db: Session,
    report_id: int,
    user_id: int,
) -> bool:

    report = get_report_by_id(db, report_id, user_id)

    if report is None:
        return False

    try:
        db.delete(report)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
