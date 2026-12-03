# PDF Extraction and OCR Evaluation Report

## 1. Objective
To evaluate the PDF ingestion and information extraction module of EvidenceGuard using digital and scanned PDF documents.

## 2. Evaluation Dataset

Five documents from project MPL001 were tested:

| Document | Extraction Method |
|---|---|
| Sanction Order | PDF Text |
| Expenditure Statement | PDF Text |
| Bill | PDF Text |
| Completion Report | PDF Text |
| Scanned Bill | OCR |

## 3. Evaluation Results

| Document | Fields Extracted | Populated Fields |
|---|---:|---:|
| Sanction Order | 6 | 6 |
| Expenditure Statement | 4 | 4 |
| Bill | 6 | 6 |
| Completion Report | 6 | 6 |
| Scanned Bill | 6 | 6 |
| **Total** | **28** | **28** |

## 4. Field Population Rate

Field Population Rate = (Populated Fields / Total Extracted Fields) × 100

= (28 / 28) × 100

**Field Population Rate = 100%**

## 5. Observations

- All five documents were processed successfully.
- Digital PDFs were processed using PDF text extraction.
- The scanned bill was processed using OCR.
- All 28 extracted field records contained populated normalized values.
- The scanned bill produced the expected project ID, work name, expenditure amount, vendor, bill number and bill date.

## 6. Limitations

The 100% result represents field population, not independently verified extraction accuracy.

Further evaluation against manually verified expected values is required to calculate actual accuracy.

## 7. Conclusion

The evaluation demonstrates that the EvidenceGuard extraction module successfully processes the tested digital and scanned PDF documents and produces populated structured field records.