"""Synthetic ZIPs only. No publisher rows or private membership reference required."""
from csv import writer
from io import BytesIO, StringIO
from itertools import combinations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_assignments import check, reader, replay


def fixture(swap=None, old=False, duplicate=False, malformed=False):
    hierarchy = [
        ["g", "One", "x", "X", "a", "A"], ["g", "One", "x", "X", "b", "B"],
        ["g", "One", "y", "Y", "c", "C"], ["h", "Two", "z", "Z", "d", "D"],
        ["h", "Two", "z", "Z", "e", "E"],
    ]
    details = list("abcd")
    if swap:
        i, j = swap
        details[i], details[j] = details[j], details[i]
    relations = [("11-a", str(i), detail) for i, detail in enumerate(details)]
    # Same occupation and task linked to sibling details. Same task ID in a different occupation.
    relations += [("11-a", "4", "a"), ("11-a", "4", "b"), ("22-b", "0", "a")]
    tasks = {}
    links = []
    for job, task, detail in relations:
        title = "Earlier" if old and task in ("1", "2") else "Same, wording"
        tasks[job, task] = [job, job, task, title]
        links.append(tasks[job, task] + [detail, detail.upper()])
    if duplicate:
        links.append(links[0])
    base = ["O*NET-SOC Code", "Title", "Task ID", "Task"]
    headers = ["GWA Element ID", "GWA Element Name", "IWA Element ID", "IWA Element Name",
               "DWA Element ID", "DWA Element Name"]
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        for name, keys, rows in [
            ("task_statements", base, list(tasks.values())),
            ("tasks_to_dwas", base + headers[4:], links),
            ("gwas_to_iwas_to_dwas", headers, hierarchy),
        ]:
            stream = StringIO(newline="")
            csv = writer(stream)
            if malformed and name == "tasks_to_dwas":
                keys[2] = keys[0]
            csv.writerow(keys)
            csv.writerows(reversed(rows) if old else rows)
            archive.writestr("synthetic/" + name + ".csv", stream.getvalue().encode("utf-8-sig"))
    return result.getvalue()


class AssignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.population = reader()
        cls.current, cls.previous = fixture(), fixture(old=True)

    def baseline(self, current):
        return self.population.contrast(BytesIO(current), BytesIO(self.previous))

    def test_overlap_order_wording_and_unused_detail(self):
        _, summary = check(self.population, self.current, self.previous)
        self.assertEqual(summary["changedText"], ["11-a/1", "11-a/2"])
        self.assertEqual(summary["unlinked"], ["e"])
        self.assertEqual(summary["associations"], 7)
        self.assertEqual(summary["statements"], 6)
        self.assertTrue(summary["unchangedProfiles"])
        profiles, _ = self.baseline(self.current)
        self.assertEqual(profiles["g"][0]["taskCount"], 4)
        self.assertEqual(profiles["g"][0]["occupationCount"], 2)

    def test_every_same_occupation_exchange(self):
        original = self.baseline(self.current)
        for pair in combinations(range(4), 2):
            with self.subTest(pair=pair):
                changed = fixture(swap=pair)
                self.assertEqual(self.baseline(changed), original)
                with self.assertRaisesRegex(ValueError, "assignments differ between editions"):
                    check(self.population, changed, self.previous)

    def reader_mistake(self, previous_only):
        original = self.baseline(self.current)
        tables = self.population.tables

        def wrong(path):
            tasks, links, hierarchy = tables(path)
            if not previous_only or any(row[3] == "Earlier" for row in tasks):
                a, b = [row for row in links if row[0] == "11-a" and row[2] in {"0", "3"}]
                a[4:], b[4:] = b[4:], a[4:]
            return tasks, links, hierarchy

        edition = "previous" if previous_only else "current"
        with patch.object(self.population, "tables", wrong):
            self.assertEqual(self.baseline(self.current), original)
            with self.assertRaisesRegex(ValueError, edition + " census disagrees"):
                check(self.population, self.current, self.previous)

    def test_identical_reader_mistake_in_both_editions(self):
        self.reader_mistake(previous_only=False)

    def test_previous_only_reader_mistake(self):
        self.reader_mistake(previous_only=True)

    def test_command_rejects_unregistered_inputs(self):
        with self.assertRaisesRegex(ValueError, "wrong archive"):
            replay(self.current, self.previous)

    def test_reject_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate publisher key"):
            check(self.population, fixture(duplicate=True), self.previous)

    def test_reject_ambiguous_key(self):
        with self.assertRaisesRegex(ValueError, "assignment key header"):
            check(self.population, fixture(malformed=True), self.previous)

    def test_reject_missing_observation(self):
        with patch.object(self.population, "contrast", return_value=({}, {})):
            with self.assertRaisesRegex(ValueError, "one observed detail join per edition"):
                check(self.population, self.current, self.previous)


if __name__ == "__main__":
    unittest.main()
