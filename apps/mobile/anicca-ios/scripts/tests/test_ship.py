"""The release command pins exactly one new source, never a used number, and stops when the workflow changed shape."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ship  # noqa: E402

WORKFLOW = """if: inputs.marketing_version == '1.13.0'
  token: inputs.qa_build_number == '202612261300'
              1.13.0:202612261300)
                release_tree=old ;;
  [[ "$BUILD_NUMBER" != 202612261300 ]]
  [[ "$BUILD_NUMBER" == 202612261300 ]]
  store = ("202612261300")
              1.13.0:202612261300)
                release_tree=old ;;
"""


class Ship(unittest.TestCase):
    def test_a_new_build_is_added_everywhere_and_the_old_one_stays(self):
        text = ship.allow(WORKFLOW, "1.13.0", "202612261700", "new")
        self.assertEqual(text.count("202612261700"), WORKFLOW.count("202612261300"))
        self.assertEqual(text.count("202612261300"), WORKFLOW.count("202612261300"))
        self.assertEqual(text.count("release_tree=new"), 2)

    def test_a_used_number_an_older_version_and_a_changed_workflow_stop(self):
        for text, version, build in [(WORKFLOW, "1.13.0", "202612261300"), (WORKFLOW, "1.12.9", "202612261700"),
                                     (WORKFLOW.replace("==", "="), "1.13.0", "202612261700")]:
            with self.assertRaises(SystemExit):
                ship.allow(text, version, build, "new")

    def test_the_next_version_goes_everywhere_the_last_one_is(self):
        """1.13.0 went live on 2026-12-27 while its fixes waited: the next number must not need a person."""
        old = WORKFLOW + """  if [[ "$MARKETING_VERSION" == 1.12.9 || "$MARKETING_VERSION" == 1.13.0 ]]; then
  if expected in ("1.12.9", "1.13.0"):
"""
        text = ship.allow(old, "1.13.1", "202612271050", "new")
        self.assertIn("== '1.13.0' || inputs.marketing_version == '1.13.1'", text)
        self.assertIn('== 1.13.0 || "$MARKETING_VERSION" == 1.13.1 ]]', text)
        self.assertIn('"1.13.0", "1.13.1")', text)
        self.assertEqual(text.count("1.13.1:202612271050)"), 2)

    def test_the_store_may_not_call_the_elder_a_guide(self):
        for words in ("Anicca – Buddhist AI Guide", "Chat with an elder", "チャットと瞑想"):
            self.assertTrue(ship.STALE.search(words))
        self.assertFalse(ship.STALE.search("Anicca – Buddhist AI Elder"))

    def test_a_later_commit_counts_only_when_the_app_is_untouched(self):
        def compared(*names, status="ahead"):
            return {"status": status, "files": [{"filename": f"{ship.FOLDER}/{n}"} for n in names]}
        self.assertTrue(ship.same_app(compared("maestro/gate/05.yaml", "scripts/ship.py")))
        self.assertFalse(ship.same_app(compared("maestro/gate/05.yaml", "aniccaios/V13/A.swift")))
        self.assertFalse(ship.same_app(compared("maestro/gate/05.yaml", status="diverged")))
        self.assertFalse(ship.same_app({"status": "ahead", "files": [
            {"filename": f"{ship.FOLDER}/maestro/a", "previous_filename": f"{ship.FOLDER}/aniccaios/a"}]}))

    def test_an_approved_version_goes_out_without_a_person(self):
        waiting = '{"data": [{"id": "v1", "attributes": {"versionString": "1.14.0", "appVersionState": "WAITING_FOR_REVIEW"}}]}'
        with mock.patch.object(ship, "problems", return_value=[]), mock.patch.object(ship.time, "sleep"), \
                mock.patch.object(ship, "run", return_value=waiting) as run:
            ship.submit("1.14.0", "202612281500")
        sent = [call.args for call in run.call_args_list]
        update = next(i for i, c in enumerate(sent) if c[:3] == ("asc", "versions", "update"))
        self.assertIn("AFTER_APPROVAL", sent[update])
        self.assertEqual(sent[update + 1][:3], ("asc", "review", "submit"))

    def test_a_walk_on_xcode_cloud_counts_when_both_languages_passed(self):
        def check(name, conclusion="success", app="xcode-cloud"):
            return {"name": f"aniccaios | Elder walk | {name} - iOS (aniccaios)", "conclusion": conclusion, "app": {"slug": app}}
        both = [check("ElderWalk-ja"), check("ElderWalk-en")]
        self.assertTrue(ship.walked_on_xcode_cloud({"check_runs": both}))
        self.assertFalse(ship.walked_on_xcode_cloud({"check_runs": both[:1]}))
        self.assertFalse(ship.walked_on_xcode_cloud({"check_runs": [both[0], check("ElderWalk-en", "failure")]}))
        self.assertFalse(ship.walked_on_xcode_cloud({"check_runs": [both[0], check("ElderWalk-en", app="github-actions")]}))


if __name__ == "__main__":
    unittest.main()
