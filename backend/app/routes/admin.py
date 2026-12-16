from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from ..config import settings
from ..database import get_db, now
from ..models import (
    Appointment,
    Conversation,
    Escalation,
    EvaluationRun,
    Followup,
    InteractionLog,
    Lead,
    Message,
    Order,
    Report,
)
from ..schemas import (
    DailyReport,
    JobView,
    LeadView,
    Metrics,
    QueueItem,
    RunView,
    Timeline,
)
from ..services import reports, sales
from .auth import admin

router = APIRouter(prefix="/admin", dependencies=[Depends(admin)])


@router.get("/leads")
def leads(
    stage: str | None = None,
    start: date | None = None,
    end: date | None = None,
    db=Depends(get_db),
) -> list[LeadView]:
    query = reports.cohort(start, end)
    if stage:
        query = query.where(Lead.stage == stage)
    return [
        sales.lead_view(db, lead)
        for lead in db.scalars(query.order_by(Lead.updated_at.desc()))
    ]


@router.get("/leads/{lead_id}")
def timeline(lead_id: int, db=Depends(get_db)) -> Timeline:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found.")

    def rows(table):
        return list(
            db.scalars(select(table).where(table.lead_id == lead.id).order_by(table.id))
        )

    conversation = rows(Conversation)[-1]
    messages = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.id)
        )
    )
    return Timeline(
        lead=sales.lead_view(db, lead),
        summary=conversation.summary,
        messages=messages,
        orders=[
            {"product_id": o.product_id, "amount": o.amount, "status": o.status}
            for o in rows(Order)
        ],
        appointments=[
            {"scheduled_at": a.scheduled_at, "status": a.status}
            for a in rows(Appointment)
        ],
        followups=rows(Followup),
        escalations=rows(Escalation),
        interactions=[
            {
                "intent": i.intent,
                "actions": i.actions,
                "objections": i.objections,
                "error": i.error,
                "disposition": i.disposition,
                "latency_ms": i.latency_ms,
            }
            for i in rows(InteractionLog)
        ],
    )


@router.get("/metrics")
def metrics(
    start: date | None = None, end: date | None = None, db=Depends(get_db)
) -> Metrics:
    return reports.metrics(db, start, end)


@router.get("/followups")
def jobs(db=Depends(get_db)) -> list[JobView]:
    return list(db.scalars(select(Followup).order_by(Followup.id.desc())))


@router.get("/escalations")
def escalations(db=Depends(get_db)) -> list[QueueItem]:
    return list(db.scalars(select(Escalation).order_by(Escalation.id.desc())))


@router.patch("/escalations/{item_id}")
def resolve(item_id: int, db=Depends(get_db)) -> QueueItem:
    item = db.get(Escalation, item_id)
    if not item:
        raise HTTPException(404, "Escalation not found.")
    item.status = "resolved"
    db.commit()
    return item


@router.get("/reports")
def history(db=Depends(get_db)) -> list[DailyReport]:
    return list(db.scalars(select(Report).order_by(Report.report_date.desc())))


@router.get("/evaluations")
def evaluations(db=Depends(get_db)) -> list[RunView]:
    return list(db.scalars(select(EvaluationRun).order_by(EvaluationRun.id.desc())))


@router.post("/demo/due/{job_id}")
def make_due(job_id: int, db=Depends(get_db)) -> JobView:
    if not settings.demo_mode:
        raise HTTPException(404)
    job = db.get(Followup, job_id)
    if not job or job.status != "pending":
        raise HTTPException(409, "Choose a pending job.")
    job.due_at = now()
    db.commit()
    return job


@router.post("/demo/report")
def sample(db=Depends(get_db)) -> DailyReport:
    if not settings.demo_mode:
        raise HTTPException(404)
    report_id = reports.generate(now().astimezone(reports.ZONE).date())
    reports.deliver_pending()
    return db.get(Report, report_id)
