from datetime import date
from pydantic import BaseModel
from app.schemas import InvoiceExtraction

TOLERANCE = 0.02


class VerificationError(BaseModel):
    code: str
    message: str


class VerificationResult(BaseModel):
    passed: bool
    math_failed: bool
    ocr_failed: bool
    errors: list[VerificationError]


def _total_in_ocr(total: float, ocr_text: str) -> bool:
    normalized_ocr = ocr_text.replace(",", "")
    candidates = {f"{total:.2f}", f"{total:.1f}"}
    if total.is_integer():
        candidates.add(str(int(total)))
    return any(candidate in normalized_ocr for candidate in candidates)


def _date_in_ocr(doc_date: date, ocr_text: str) -> bool:
    ocr_lower = ocr_text.lower()
    formats = [
        "%Y-%m-%d", "%Y/%m/%d",
        "%d/%m/%Y", "%m/%d/%Y",
        "%d-%m-%Y", "%m-%d-%Y",
        "%d.%m.%Y",
        "%d %b %Y", "%b %d, %Y", "%d %B %Y",
    ]
    return any(doc_date.strftime(fmt).lower() in ocr_lower for fmt in formats)


def verify_extraction(
    extraction: InvoiceExtraction,
    raw_ocr_text: str,
) -> VerificationResult:
    errors: list[VerificationError] = []
    math_failed = False
    ocr_failed = False

    # 1. Line-item sum check (runs when line items are present)
    if extraction.line_items:
        line_sum = sum(
            item.quantity * item.unit_price for item in extraction.line_items
        )
        if abs(line_sum - extraction.subtotal) > TOLERANCE:
            math_failed = True
            errors.append(
                VerificationError(
                    code="line_item_sum_mismatch",
                    message=(
                        f"Line items sum to {line_sum:.2f}, "
                        f"but subtotal is {extraction.subtotal:.2f}."
                    ),
                )
            )

    # 2. Total reconciliation check
    expected_total = extraction.subtotal + extraction.tax - extraction.discount
    if abs(expected_total - extraction.total) > TOLERANCE:
        math_failed = True
        errors.append(
            VerificationError(
                code="total_mismatch",
                message=(
                    f"subtotal ({extraction.subtotal:.2f}) + tax ({extraction.tax:.2f}) "
                    f"- discount ({extraction.discount:.2f}) = {expected_total:.2f}, "
                    f"but total is {extraction.total:.2f}."
                ),
            )
        )

    # 3. OCR cross-verification (total and date)
    if raw_ocr_text.strip():
        if not _total_in_ocr(extraction.total, raw_ocr_text):
            ocr_failed = True
            errors.append(
                VerificationError(
                    code="ocr_total_disagreement",
                    message=f"Extracted total {extraction.total:.2f} not found in OCR text.",
                )
            )
        if not _date_in_ocr(extraction.date, raw_ocr_text):
            ocr_failed = True
            errors.append(
                VerificationError(
                    code="ocr_date_disagreement",
                    message=f"Extracted date {extraction.date.isoformat()} not found in OCR text.",
                )
            )

    return VerificationResult(
        passed=len(errors) == 0,
        math_failed=math_failed,
        ocr_failed=ocr_failed,
        errors=errors,
    )