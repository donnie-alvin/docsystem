# User journey — AP invoice intake

**Scenario:** An intake clerk uploads a synthetic supplier invoice. An AP reviewer confirms the header against the source; an analyst uses corrections and a separate benchmark to prioritize extraction improvements.

| Step | Who and what they do | System response and acceptance criterion |
|---|---|---|
| 1. Submit | Clerk signs in and uploads an invoice PDF. | Show accepted, duplicate, or rejected with a useful next step. Duplicate submission in the same organization reopens the existing item rather than running it twice. |
| 2. Track | Clerk checks the item status. | Show queued, processing, or review-ready; distinguish no text from an extraction failure. A valid scanned PDF stays available for manual entry. |
| 3. Review evidence | Reviewer opens the next item and compares the PDF against extracted fields. | Show the source, page and evidence snippet where known; flag missing required fields, ambiguous values and total mismatches. Keyboard-only navigation must be possible. |
| 4. Correct | Reviewer changes an incorrectly extracted invoice number, enters a missing due date if visible, and selects why the extraction was wrong. | Persist draft changes separately from original candidates. Missing optional data may remain blank. A stale browser tab must not overwrite a newer review. |
| 5. Decide | Reviewer approves a valid record or rejects it with a reason. | Approval must be explicit and blocked while required validations fail. Rejection does not emit a downstream record. |
| 6. Export | Reviewer downloads the approved JSON. | Export the frozen version only, with document ID, schema version and approval metadata. Repeated exports return the same payload and are separately audited. |
| 7. Improve | Analyst opens Error Analysis and filters by field, reason or extraction version. | Show correction counts and denominators, alongside a separately labelled fixture benchmark. No raw supplier identifiers or invoice contents are exposed to the analyst role. |

## Example walkthrough

Use `fixtures/pdfs/correction-example.pdf` (to be generated). It contains two labelled invoice numbers so the extractor should abstain and mark the invoice number ambiguous. The reviewer uses the invoice context to enter `INV-1042`, records an **ambiguous source** correction, and approves an internally consistent record: USD 100.00 subtotal + USD 15.00 tax = USD 115.00 total. The approved export contains `INV-1042`; the original snapshot still has an unresolved candidate and supporting evidence. The reviewed-data report counts one correction on `invoice_number`.

**Alternate paths:** A scanned invoice requires transcription; an invalid PDF is rejected at intake; an arithmetic discrepancy blocks approval until values are reconciled with the source or the reviewer rejects the item. Any item missing a required value remains reviewable but not approvable.
