from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.phase4_admission import (
    AdmissionApplicationCreate,
    AdmissionApplicationStatusUpdate,
    AdmissionApplicationUpdate,
    AdmissionAssessmentCreate,
    AdmissionAssessmentUpdate,
    AdmissionDecisionCreate,
    AdmissionDocumentCreate,
    AdmissionDocumentUpdate,
    AdmissionEnrollmentCreate,
    AdmissionEnquiryCreate,
    AdmissionOfferCreate,
    AdmissionOfferResponse,
)
from app.services.phase4_admission import (
    AdmissionError,
    add_document,
    convert_to_enrollment,
    create_application,
    create_enquiry,
    issue_offer,
    get_decision,
    get_offer,
    list_applications,
    list_assessments,
    list_documents,
    list_enquiries,
    record_decision,
    respond_to_offer,
    schedule_assessment,
    transition_application,
    update_application,
    update_assessment,
    update_document,
)


router = APIRouter(prefix="/admission", tags=["admission"])


def _error(exc: AdmissionError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(
                db,
                tenant_id=tenant_id,
                actor=actor,
                **kwargs,
            )
        )
    except AdmissionError as exc:
        raise _error(exc) from exc


@router.post("/enquiries", status_code=status.HTTP_201_CREATED)
def admission_enquiry(
    payload: AdmissionEnquiryCreate,
    context=Depends(require_permission("admission.enquiries.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_enquiry,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.get("/enquiries")
def admission_enquiries(
    context=Depends(require_permission("admission.enquiries.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_enquiries(db, tenant_id=tenant_id))


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def admission_application(
    payload: AdmissionApplicationCreate,
    context=Depends(require_permission("admission.applications.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_application,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.get("/applications")
def admission_applications(
    context=Depends(require_permission("admission.applications.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_applications(db, tenant_id=tenant_id))


@router.patch("/applications/{application_id}")
def edit_admission_application(
    application_id: UUID,
    payload: AdmissionApplicationUpdate,
    context=Depends(require_permission("admission.applications.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        update_application,
        context=context,
        db=db,
        application_id=application_id,
        changes=payload.model_dump(exclude_unset=True),
    )


@router.post("/applications/{application_id}/status")
def admission_application_status(
    application_id: UUID,
    payload: AdmissionApplicationStatusUpdate,
    context=Depends(require_permission("admission.applications.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        transition_application,
        context=context,
        db=db,
        application_id=application_id,
        status=payload.status,
        reason=payload.reason,
    )


@router.post("/applications/{application_id}/documents", status_code=status.HTTP_201_CREATED)
def admission_document(
    application_id: UUID,
    payload: AdmissionDocumentCreate,
    context=Depends(require_permission("admission.documents.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        add_document,
        context=context,
        db=db,
        application_id=application_id,
        data=payload.model_dump(),
    )


@router.get("/applications/{application_id}/documents")
def admission_documents(
    application_id: UUID,
    context=Depends(require_permission("admission.documents.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        list_documents(
            db,
            tenant_id=tenant_id,
            application_id=application_id,
        )
    )


@router.patch("/applications/{application_id}/documents/{document_id}")
def edit_admission_document(
    application_id: UUID,
    document_id: UUID,
    payload: AdmissionDocumentUpdate,
    context=Depends(require_permission("admission.documents.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        update_document,
        context=context,
        db=db,
        application_id=application_id,
        document_id=document_id,
        changes=payload.model_dump(exclude_unset=True),
    )


@router.post("/applications/{application_id}/assessments", status_code=status.HTTP_201_CREATED)
def admission_assessment(
    application_id: UUID,
    payload: AdmissionAssessmentCreate,
    context=Depends(require_permission("admission.assessments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        schedule_assessment,
        context=context,
        db=db,
        application_id=application_id,
        data=payload.model_dump(),
    )


@router.patch("/applications/{application_id}/assessments/{assessment_id}")
def edit_admission_assessment(
    application_id: UUID,
    assessment_id: UUID,
    payload: AdmissionAssessmentUpdate,
    context=Depends(require_permission("admission.assessments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        update_assessment,
        context=context,
        db=db,
        application_id=application_id,
        assessment_id=assessment_id,
        changes=payload.model_dump(exclude_unset=True),
    )


@router.get("/applications/{application_id}/assessments")
def admission_assessments(
    application_id: UUID,
    context=Depends(require_permission("admission.assessments.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        list_assessments(
            db,
            tenant_id=tenant_id,
            application_id=application_id,
        )
    )


@router.post("/applications/{application_id}/decision")
def admission_decision(
    application_id: UUID,
    payload: AdmissionDecisionCreate,
    context=Depends(require_permission("admission.decisions.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        record_decision,
        context=context,
        db=db,
        application_id=application_id,
        decision=payload.decision,
        reason=payload.reason,
    )


@router.get("/applications/{application_id}/decision")
def admission_decision_read(
    application_id: UUID,
    context=Depends(require_permission("admission.decisions.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        get_decision(
            db,
            tenant_id=tenant_id,
            application_id=application_id,
        )
    )


@router.post("/applications/{application_id}/offer")
def admission_offer(
    application_id: UUID,
    payload: AdmissionOfferCreate,
    context=Depends(require_permission("admission.offers.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        issue_offer,
        context=context,
        db=db,
        application_id=application_id,
        expires_at=payload.expires_at,
        terms=payload.terms,
    )


@router.get("/applications/{application_id}/offer")
def admission_offer_read(
    application_id: UUID,
    context=Depends(require_permission("admission.offers.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        get_offer(
            db,
            tenant_id=tenant_id,
            application_id=application_id,
        )
    )


@router.post("/applications/{application_id}/offer-response")
def admission_offer_response(
    application_id: UUID,
    payload: AdmissionOfferResponse,
    context=Depends(require_permission("admission.offers.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        respond_to_offer,
        context=context,
        db=db,
        application_id=application_id,
        status=payload.status,
    )


@router.post("/applications/{application_id}/convert")
def admission_convert(
    application_id: UUID,
    payload: AdmissionEnrollmentCreate,
    context=Depends(require_permission("admission.enrollment.convert")),
    db: Session = Depends(get_db),
):
    return _call(
        convert_to_enrollment,
        context=context,
        db=db,
        application_id=application_id,
        class_id=payload.class_id,
        section_id=payload.section_id,
        admission_number=payload.admission_number,
    )
