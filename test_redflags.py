import unittest

from modules.redflags import check_red_flags


def doc(name, doc_type, **fields):
    return {
        "source_file": name,
        "document_type": doc_type,
        "fields": [
            {"field": k, "raw_value": v, "page": 1, "confidence": 90}
            for k, v in fields.items()
        ],
    }


RECORD = {
    "project_id": "SYN005",
    "sanctioned_amount": 1700000,
    "expenditure_amount": 1700000,
    "completion_date": "2026-06-09",
}


class TestRedFlags(unittest.TestCase):
    def test_overspend_fires(self):
        docs = [doc("bill.pdf", "bill", bill_amount="Rs. 18,00,000")]
        findings = check_red_flags(RECORD, docs)
        flag = [f for f in findings if f["field"] == "overspend"]
        self.assertEqual(len(flag), 1)
        self.assertEqual(flag[0]["difference"], 100000)
        self.assertEqual(flag[0]["result"], "conflict")

    def test_no_overspend_within_sanction(self):
        docs = [doc("bill.pdf", "bill", bill_amount="Rs. 17,00,000")]
        self.assertEqual(check_red_flags(RECORD, docs), [])

    def test_late_bill_fires(self):
        docs = [doc("bill.pdf", "bill", bill_date="2026-06-20")]
        findings = check_red_flags(RECORD, docs)
        self.assertEqual([f["field"] for f in findings], ["late_bill"])

    def test_bill_on_time_gives_no_flag(self):
        docs = [doc("bill.pdf", "bill", bill_date="2026-06-01")]
        self.assertEqual(check_red_flags(RECORD, docs), [])

    def test_missing_data_gives_no_flag(self):
        self.assertEqual(check_red_flags({}, []), [])


if __name__ == "__main__":
    unittest.main()