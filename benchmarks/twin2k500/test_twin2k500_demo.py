import unittest

from benchmarks.twin2k500.twin2k500_demo import question_text


class TestTwin2KQuestionText(unittest.TestCase):
    def test_matrix_with_explicit_rows_id_uses_id_match(self):
        entry = {
            "QuestionID": "QID25",
            "QuestionType": "Matrix",
            "QuestionText": "I see myself as someone who...",
            "Rows": ["Is talkative", "Tends to find fault with others"],
            "RowsID": ["1", "4"],
            "csv_columns": ["QID25_1", "QID25_4"],
        }
        self.assertEqual(
            question_text("QID25_1", entry),
            "I see myself as someone who... - Is talkative",
        )
        self.assertEqual(
            question_text("QID25_4", entry),
            "I see myself as someone who... - Tends to find fault with others",
        )

    def test_matrix_with_null_rows_id_falls_back_to_csv_columns_position(self):
        """Regression for #9833: RowsID=None must not drop matrix row labels."""
        entry = {
            "QuestionID": "QID198",
            "QuestionType": "Matrix",
            "QuestionText": "Rate each statement",
            "Rows": ["Statement A", "Statement B", "Statement C"],
            "RowsID": None,
            "csv_columns": ["QID198_1", "QID198_2", "QID198_3"],
        }
        texts = [question_text(col, entry) for col in entry["csv_columns"]]
        self.assertEqual(
            texts,
            [
                "Rate each statement - Statement A",
                "Rate each statement - Statement B",
                "Rate each statement - Statement C",
            ],
        )
        self.assertEqual(len(set(texts)), 3)

    def test_matrix_with_null_rows_id_and_no_csv_columns_uses_numeric_suffix(self):
        entry = {
            "QuestionID": "QID288",
            "QuestionType": "Matrix",
            "QuestionText": "How likely are you to choose:",
            "Rows": ["Option Alpha", "Option Beta"],
            "RowsID": None,
        }
        self.assertEqual(
            question_text("QID288_1", entry),
            "How likely are you to choose: - Option Alpha",
        )
        self.assertEqual(
            question_text("QID288_2", entry),
            "How likely are you to choose: - Option Beta",
        )

    def test_non_matrix_mc_question_unchanged(self):
        entry = {
            "QuestionID": "QID11",
            "QuestionType": "MC",
            "QuestionText": "  What is your   age group?  ",
            "Options": ["18-29", "30-49"],
        }
        self.assertEqual(question_text("QID11", entry), "What is your age group?")


if __name__ == "__main__":
    unittest.main()
