from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.phase4_admission import (
    AdmissionApplication,
    AdmissionApplicationStatus,
    AdmissionAssessment,
    AdmissionAssessmentStatus,
    AdmissionDecision,
    AdmissionDecisionType,
    AdmissionDocument,
    AdmissionDocumentStatus,
    AdmissionEnrollmentConversion,
    AdmissionEnquiry,
    AdmissionOffer,
    AdmissionOfferStatus,
)
from app.models.school_academic import (
    Guardian,
    GuardianStudentLink,
    RecordStatus,
    SchoolClass,
    SchoolSection,
    Student,
    StudentEnrollment,
)
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class AdmissionError(Exception):
    pass


def _audit(
    db: Session,
    *,
    actor: SchoolUser,
    tenant_id: UUID,
    action: str,
    target_type: str,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    record_audit_event(
        db,
        actor_id=actor.id,
        actor_type="school_user",
        tenant_id=tenant_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
    )


def _application(
    db: Session, *, tenant_id: UUID, application_id: UUID
) -> AdmissionApplication:
    application = db.get(AdmissionApplication, application_id)
    if application is None or application.tenant_id != tenant_id:
        raise AdmissionError("Admission application not found")
    return application


def create_enquiry(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    data: dict,
) -> AdmissionEnquiry:
    enquiry = AdmissionEnquiry(tenant_id=tenant_id, **data)
    db.add(enquiry)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_enquiry.created",
        target_type="admission_enquiry",
        target_id=enquiry.id,
    )
    db.commit()
    db.refresh(enquiry)
    return enquiry


def list_enquiries(db: Session, *, tenant_id: UUID) -> list[AdmissionEnquiry]:
    return db.scalars(
        select(AdmissionEnquiry)
        .where(AdmissionEnquiry.tenant_id == tenant_id)
        .order_by(AdmissionEnquiry.created_at.desc())
    ).all()


def create_application(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    data: dict,
) -> AdmissionApplication:
    duplicate = db.scalar(
        select(AdmissionApplication).where(
            AdmissionApplication.tenant_id == tenant_id,
            AdmissionApplication.guardian_phone == data["guardian_phone"],
            AdmissionApplication.applicant_name == data["applicant_name"],
        )
    )
    application_number = f"ADM-{uuid4().hex[:12].upper()}"
    application = AdmissionApplication(
        tenant_id=tenant_id,
        application_number=application_number,
        duplicate_warning=duplicate is not None,
        **data,
    )
    db.add(application)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_application.created",
        target_type="admission_application",
        target_id=application.id,
        metadata={"application_number": application_number},
    )
    db.commit()
    db.refresh(application)
    return application


def list_applications(db: Session, *, tenant_id: UUID) -> list[AdmissionApplication]:
    return db.scalars(
        select(AdmissionApplication)
        .where(AdmissionApplication.tenant_id == tenant_id)
        .order_by(AdmissionApplication.created_at.desc())
    ).all()


def update_application(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    changes: dict,
) -> AdmissionApplication:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    if application.status not in {
        AdmissionApplicationStatus.DRAFT,
        AdmissionApplicationStatus.SUBMITTED,
    }:
        raise AdmissionError("Application cannot be edited in its current state")
    for key, value in changes.items():
        setattr(application, key, value)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_application.updated",
        target_type="admission_application",
        target_id=application.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(application)
    return application


def transition_application(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    status: AdmissionApplicationStatus,
    reason: str | None,
) -> AdmissionApplication:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    allowed = {
        AdmissionApplicationStatus.SUBMITTED: {
            AdmissionApplicationStatus.DRAFT
        },
        AdmissionApplicationStatus.UNDER_REVIEW: {
            AdmissionApplicationStatus.SUBMITTED
        },
        AdmissionApplicationStatus.ASSESSMENT: {
            AdmissionApplicationStatus.UNDER_REVIEW
        },
        AdmissionApplicationStatus.OFFERED: {
            AdmissionApplicationStatus.ASSESSMENT,
            AdmissionApplicationStatus.UNDER_REVIEW,
        },
        AdmissionApplicationStatus.REJECTED: {
            AdmissionApplicationStatus.UNDER_REVIEW,
            AdmissionApplicationStatus.ASSESSMENT,
        },
        AdmissionApplicationStatus.WAITLIST: {
            AdmissionApplicationStatus.UNDER_REVIEW,
            AdmissionApplicationStatus.ASSESSMENT,
        },
        AdmissionApplicationStatus.WITHDRAWN: {
            AdmissionApplicationStatus.DRAFT,
            AdmissionApplicationStatus.SUBMITTED,
            AdmissionApplicationStatus.UNDER_REVIEW,
            AdmissionApplicationStatus.ASSESSMENT,
        },
    }
    if status not in allowed or application.status not in allowed[status]:
        raise AdmissionError("Application status transition is not allowed")
    application.status = status
    application.review_reason = reason
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_application.status_changed",
        target_type="admission_application",
        target_id=application.id,
        metadata={"status": status.value, "reason": reason},
    )
    db.commit()
    db.refresh(application)
    return application


def add_document(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    data: dict,
) -> AdmissionDocument:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    document = AdmissionDocument(
        tenant_id=tenant_id,
        application_id=application.id,
        **data,
    )
    db.add(document)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_document.created",
        target_type="admission_document",
        target_id=document.id,
    )
    db.commit()
    db.refresh(document)
    return document


def list_documents(
    db: Session, *, tenant_id: UUID, application_id: UUID
) -> list[AdmissionDocument]:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    return db.scalars(
        select(AdmissionDocument)
        .where(
            AdmissionDocument.tenant_id == tenant_id,
            AdmissionDocument.application_id == application_id,
        )
        .order_by(AdmissionDocument.document_type)
    ).all()


def update_document(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    document_id: UUID,
    changes: dict,
) -> AdmissionDocument:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    document = db.get(AdmissionDocument, document_id)
    if (
        document is None
        or document.tenant_id != tenant_id
        or document.application_id != application_id
    ):
        raise AdmissionError("Admission document not found")
    for key, value in changes.items():
        setattr(document, key, value)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_document.updated",
        target_type="admission_document",
        target_id=document.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(document)
    return document


def schedule_assessment(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    data: dict,
) -> AdmissionAssessment:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    if application.status not in {
        AdmissionApplicationStatus.UNDER_REVIEW,
        AdmissionApplicationStatus.ASSESSMENT,
    }:
        raise AdmissionError("Assessment cannot be scheduled in this state")
    assessment = AdmissionAssessment(
        tenant_id=tenant_id,
        application_id=application.id,
        **data,
    )
    db.add(assessment)
    application.status = AdmissionApplicationStatus.ASSESSMENT
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_assessment.scheduled",
        target_type="admission_assessment",
        target_id=assessment.id,
    )
    db.commit()
    db.refresh(assessment)
    return assessment


def update_assessment(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    assessment_id: UUID,
    changes: dict,
) -> AdmissionAssessment:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    assessment = db.get(AdmissionAssessment, assessment_id)
    if (
        assessment is None
        or assessment.tenant_id != tenant_id
        or assessment.application_id != application_id
    ):
        raise AdmissionError("Admission assessment not found")
    for key, value in changes.items():
        setattr(assessment, key, value)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_assessment.updated",
        target_type="admission_assessment",
        target_id=assessment.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(assessment)
    return assessment


def list_assessments(
    db: Session, *, tenant_id: UUID, application_id: UUID
) -> list[AdmissionAssessment]:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    return db.scalars(
        select(AdmissionAssessment)
        .where(
            AdmissionAssessment.tenant_id == tenant_id,
            AdmissionAssessment.application_id == application_id,
        )
        .order_by(AdmissionAssessment.scheduled_at)
    ).all()


def get_decision(
    db: Session, *, tenant_id: UUID, application_id: UUID
) -> AdmissionDecision | None:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    return db.scalar(
        select(AdmissionDecision).where(
            AdmissionDecision.tenant_id == tenant_id,
            AdmissionDecision.application_id == application_id,
        )
    )


def get_offer(
    db: Session, *, tenant_id: UUID, application_id: UUID
) -> AdmissionOffer | None:
    _application(db, tenant_id=tenant_id, application_id=application_id)
    return db.scalar(
        select(AdmissionOffer).where(
            AdmissionOffer.tenant_id == tenant_id,
            AdmissionOffer.application_id == application_id,
        )
    )


def record_decision(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    decision: AdmissionDecisionType,
    reason: str | None,
) -> AdmissionDecision:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    existing = db.scalar(
        select(AdmissionDecision).where(
            AdmissionDecision.tenant_id == tenant_id,
            AdmissionDecision.application_id == application.id,
        )
    )
    if existing:
        raise AdmissionError("Admission decision already recorded")
    if application.status not in {
        AdmissionApplicationStatus.UNDER_REVIEW,
        AdmissionApplicationStatus.ASSESSMENT,
    }:
        raise AdmissionError("Decision cannot be recorded in this state")
    record = AdmissionDecision(
        tenant_id=tenant_id,
        application_id=application.id,
        decision=decision,
        reason=reason,
        decided_by_user_id=actor.id,
        decided_at=datetime.now(timezone.utc),
    )
    if decision == AdmissionDecisionType.OFFER:
        application.status = AdmissionApplicationStatus.OFFERED
    elif decision == AdmissionDecisionType.REJECT:
        application.status = AdmissionApplicationStatus.REJECTED
    else:
        application.status = AdmissionApplicationStatus.WAITLIST
    db.add(record)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_decision.recorded",
        target_type="admission_decision",
        target_id=record.id,
        metadata={"decision": decision.value, "reason": reason},
    )
    db.commit()
    db.refresh(record)
    return record


def issue_offer(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    expires_at: datetime | None,
    terms: dict,
) -> AdmissionOffer:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    decision = db.scalar(
        select(AdmissionDecision).where(
            AdmissionDecision.tenant_id == tenant_id,
            AdmissionDecision.application_id == application.id,
            AdmissionDecision.decision == AdmissionDecisionType.OFFER,
        )
    )
    if decision is None or application.status != AdmissionApplicationStatus.OFFERED:
        raise AdmissionError("A recorded offer decision is required")
    existing = db.scalar(
        select(AdmissionOffer).where(
            AdmissionOffer.tenant_id == tenant_id,
            AdmissionOffer.application_id == application.id,
        )
    )
    if existing:
        raise AdmissionError("An offer already exists")
    offer = AdmissionOffer(
        tenant_id=tenant_id,
        application_id=application.id,
        offer_number=f"OFFER-{uuid4().hex[:12].upper()}",
        expires_at=expires_at,
        terms=terms,
    )
    db.add(offer)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_offer.issued",
        target_type="admission_offer",
        target_id=offer.id,
    )
    db.commit()
    db.refresh(offer)
    return offer


def respond_to_offer(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    status: AdmissionOfferStatus,
) -> AdmissionOffer:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    offer = db.scalar(
        select(AdmissionOffer).where(
            AdmissionOffer.tenant_id == tenant_id,
            AdmissionOffer.application_id == application.id,
        )
    )
    if offer is None or offer.status != AdmissionOfferStatus.ISSUED:
        raise AdmissionError("Offer is not available for response")
    if status not in {
        AdmissionOfferStatus.ACCEPTED,
        AdmissionOfferStatus.DECLINED,
    }:
        raise AdmissionError("Invalid offer response")
    offer.status = status
    if status == AdmissionOfferStatus.ACCEPTED:
        offer.accepted_at = datetime.now(timezone.utc)
    else:
        offer.declined_at = datetime.now(timezone.utc)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_offer.responded",
        target_type="admission_offer",
        target_id=offer.id,
        metadata={"status": status.value},
    )
    db.commit()
    db.refresh(offer)
    return offer


def convert_to_enrollment(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    application_id: UUID,
    class_id: UUID,
    section_id: UUID,
    admission_number: str,
) -> AdmissionEnrollmentConversion:
    application = _application(
        db, tenant_id=tenant_id, application_id=application_id
    )
    offer = db.scalar(
        select(AdmissionOffer).where(
            AdmissionOffer.tenant_id == tenant_id,
            AdmissionOffer.application_id == application.id,
            AdmissionOffer.status == AdmissionOfferStatus.ACCEPTED,
        )
    )
    if offer is None:
        raise AdmissionError("Accepted offer is required")
    existing = db.scalar(
        select(AdmissionEnrollmentConversion).where(
            AdmissionEnrollmentConversion.tenant_id == tenant_id,
            AdmissionEnrollmentConversion.application_id == application.id,
        )
    )
    if existing:
        raise AdmissionError("Application has already been converted")

    school_class = db.get(SchoolClass, class_id)
    section = db.get(SchoolSection, section_id)
    if (
        school_class is None
        or section is None
        or school_class.tenant_id != tenant_id
        or section.tenant_id != tenant_id
        or school_class.academic_year_id != application.academic_year_id
        or section.class_id != class_id
    ):
        raise AdmissionError("Class or section is invalid for this academic year")

    name_parts = application.applicant_name.split(maxsplit=1)
    student = Student(
        tenant_id=tenant_id,
        admission_number=admission_number,
        first_name=name_parts[0],
        last_name=name_parts[1] if len(name_parts) > 1 else "",
        date_of_birth=application.date_of_birth,
        status=RecordStatus.ACTIVE,
    )
    db.add(student)
    db.flush()

    guardian = db.scalar(
        select(Guardian).where(
            Guardian.tenant_id == tenant_id,
            Guardian.phone == application.guardian_phone,
        )
    )
    if guardian is None:
        guardian = Guardian(
            tenant_id=tenant_id,
            full_name=application.guardian_name,
            email=application.guardian_email,
            phone=application.guardian_phone,
        )
        db.add(guardian)
        db.flush()
    guardian_link = GuardianStudentLink(
        tenant_id=tenant_id,
        guardian_id=guardian.id,
        student_id=student.id,
        relationship="guardian",
        is_primary=True,
    )
    db.add(guardian_link)

    enrollment = StudentEnrollment(
        tenant_id=tenant_id,
        student_id=student.id,
        academic_year_id=application.academic_year_id,
        class_id=class_id,
        section_id=section_id,
        status=RecordStatus.ACTIVE,
    )
    db.add(enrollment)
    db.flush()
    conversion = AdmissionEnrollmentConversion(
        tenant_id=tenant_id,
        application_id=application.id,
        student_id=student.id,
        enrollment_id=enrollment.id,
        converted_by_user_id=actor.id,
        converted_at=datetime.now(timezone.utc),
    )
    application.status = AdmissionApplicationStatus.ENROLLED
    db.add(conversion)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="admission_application.enrolled",
        target_type="admission_enrollment_conversion",
        target_id=conversion.id,
        metadata={
            "student_id": str(student.id),
            "enrollment_id": str(enrollment.id),
        },
    )
    db.commit()
    db.refresh(conversion)
    return conversion
