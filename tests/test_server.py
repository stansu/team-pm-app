"""Unit tests for the pure helpers in pm_server-v11.py.

The server is a single-file, zero-dependency app. These tests import it by
path (the filename contains a hyphen) and exercise date handling, password
hashing, task/holiday normalisation and permission helpers without starting
the HTTP server.
"""

import datetime
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("pm_server_v11", ROOT / "pm_server-v11.py")
pm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pm)


class DateNormalizationTests(unittest.TestCase):
    def test_iso_date(self):
        self.assertTrue(pm.is_valid_iso_date("2026-12-25"))
        self.assertFalse(pm.is_valid_iso_date("2026/12/25"))
        self.assertFalse(pm.is_valid_iso_date(""))

    def test_normalize_dt_upgrades_date_only(self):
        self.assertEqual(pm.normalize_dt("2026-12-25"), "2026-12-25T09:00")
        self.assertEqual(pm.normalize_dt("2026-12-25", default_time="18:00"), "2026-12-25T18:00")

    def test_normalize_dt_keeps_time_and_drops_seconds(self):
        self.assertEqual(pm.normalize_dt("2026-12-25 08:15"), "2026-12-25T08:15")
        self.assertEqual(pm.normalize_dt("2026-12-25T08:15:59"), "2026-12-25T08:15")

    def test_normalize_dt_empty(self):
        self.assertEqual(pm.normalize_dt("", allow_empty=True), "")
        self.assertRegex(pm.normalize_dt(""), r"^\d{4}-\d{2}-\d{2}T09:00$")


class PasswordHashTests(unittest.TestCase):
    def test_pin_round_trip(self):
        member = {"id": "u1", "pinHash": pm.hash_pin("u1", "1234")}
        self.assertTrue(pm.verify_pin(member, "1234"))
        self.assertFalse(pm.verify_pin(member, "9999"))
        self.assertTrue(pm.verify_pin({"id": "u1", "pinHash": ""}, "anything"))

    def test_view_pass_round_trip(self):
        data = {"viewPassHash": pm.hash_view_pass("8888")}
        self.assertTrue(pm.verify_view_pass(data, "8888"))
        self.assertFalse(pm.verify_view_pass(data, "0000"))
        self.assertTrue(pm.verify_view_pass({}, "anything"))

    def test_hashes_differ_by_member(self):
        self.assertNotEqual(pm.hash_pin("u1", "1234"), pm.hash_pin("u2", "1234"))


class TaskNormalizationTests(unittest.TestCase):
    def test_defaults_and_clamping(self):
        task = pm.normalize_task(
            {
                "title": "  Demo task  ",
                "start": "2026-01-05",
                "end": "2026-01-01",  # before start -> end is pulled to start
                "progress": "150",
                "color": "#aAbBcC",
            },
            default_member="bob",
        )
        self.assertEqual(task["title"], "Demo task")
        self.assertEqual(task["assignee"], "bob")
        self.assertEqual(task["start"], "2026-01-05T09:00")
        self.assertEqual(task["end"], task["start"])
        self.assertEqual(task["progress"], 100)
        self.assertEqual(task["color"], "#aabbcc")
        self.assertEqual(task["status"], "todo")

    def test_invalid_values_fall_back(self):
        task = pm.normalize_task(
            {"title": "", "start": "not-a-date", "progress": -20, "color": "red"}
        )
        self.assertEqual(task["title"], "未命名任務")
        self.assertEqual(task["progress"], 0)
        self.assertEqual(task["color"], "")
        self.assertRegex(task["start"], r"^\d{4}-\d{2}-\d{2}T09:00$")

    def test_milestone_has_no_duration(self):
        task = pm.normalize_task(
            {"title": "Milestone", "start": "2026-02-01", "end": "2026-02-10", "isMilestone": True}
        )
        self.assertEqual(task["end"], task["start"])

    def test_self_references_are_cleared(self):
        task = pm.normalize_task(
            {"id": "t1", "title": "Self", "start": "2026-01-01", "dep": "t1", "parentId": "t1"}
        )
        self.assertEqual(task["dep"], "")
        self.assertEqual(task["parentId"], "")


class HolidayTests(unittest.TestCase):
    def test_normalize_holidays_filters_and_sorts(self):
        holidays = pm.normalize_holidays(
            [
                {"name": "B", "start": "2026-02-01", "end": "2026-02-03"},
                {"name": "A", "start": "2026-01-01", "end": "2026-01-02"},
                {"name": "bad date", "start": "2026-13-01", "end": "2026-13-02"},
                "not-a-dict",
                {"name": "reversed", "start": "2026-03-02", "end": "2026-03-01"},
            ]
        )
        self.assertEqual([h["name"] for h in holidays], ["A", "B", "reversed"])
        self.assertEqual(holidays[-1]["end"], "2026-03-02")
        for holiday in holidays:
            self.assertTrue(holiday["id"])

    def test_default_preset_is_copied(self):
        holidays = pm.normalize_holidays(None, use_default_if_missing=True)
        self.assertEqual(len(holidays), len(pm.DEFAULT_HOLIDAYS_PRESET))
        holidays[0]["name"] = "changed"
        self.assertNotEqual(pm.DEFAULT_HOLIDAYS_PRESET[0]["name"], "changed")

    def test_merge_adjacent_intervals(self):
        merged = pm.compute_merged_holiday_intervals(
            [
                {"name": "A", "start": "2026-01-01", "end": "2026-01-02"},
                {"name": "B", "start": "2026-01-03", "end": "2026-01-04"},
            ]
        )
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0][0], datetime.datetime(2026, 1, 1))
        self.assertEqual(merged[0][1], datetime.datetime(2026, 1, 5))
        self.assertEqual(merged[0][2], ["A", "B"])

    def test_split_interval_by_holiday(self):
        segments, hit_names = pm.split_task_interval_by_holidays(
            "2026-01-01T09:00",
            "2026-01-05T18:00",
            [{"name": "New Year", "start": "2026-01-02", "end": "2026-01-02"}],
        )
        self.assertEqual(hit_names, ["New Year"])
        self.assertEqual(
            [seg[0] for seg in segments],
            ["2026-01-01T09:00", "2026-01-03T09:00"],
        )
        self.assertEqual(segments[0][1], "2026-01-01T18:00")
        self.assertEqual(segments[1][1], "2026-01-05T18:00")

    def test_split_interval_without_holidays_is_one_segment(self):
        segments, hit_names = pm.split_task_interval_by_holidays(
            "2026-01-01T09:00", "2026-01-02T18:00", []
        )
        self.assertEqual(len(segments), 1)
        self.assertEqual(hit_names, [])


class ParentAndMemberTests(unittest.TestCase):
    def test_parent_cycle_detection(self):
        tasks = [
            {"id": "a", "parentId": ""},
            {"id": "b", "parentId": "a"},
            {"id": "c", "parentId": "b"},
        ]
        self.assertTrue(pm.has_parent_cycle(tasks, "a", "a"))
        self.assertTrue(pm.has_parent_cycle(tasks, "a", "c"))
        self.assertFalse(pm.has_parent_cycle(tasks, "c", "a"))

    def test_sanitize_project_parents(self):
        tasks = [
            {"id": "a", "parentId": "b"},
            {"id": "b", "parentId": "a"},
            {"id": "c", "parentId": "missing"},
        ]
        self.assertTrue(pm.sanitize_project_parents(tasks))
        # The cycle is broken by clearing one edge; the remaining parent link is valid.
        self.assertEqual(tasks[0]["parentId"], "")
        self.assertEqual(tasks[1]["parentId"], "a")
        self.assertEqual(tasks[2]["parentId"], "")

    def test_normalize_members_upgrades_legacy_shapes(self):
        members = pm.normalize_members(["Alice", "Bob", "Alice", " admin "])
        self.assertEqual([m["name"] for m in members], ["Alice", "Bob", "admin"])
        self.assertEqual(members[0]["role"], "sysadmin")
        self.assertTrue(members[0]["pinHash"])
        self.assertEqual(members[2]["role"], "member")

    def test_normalize_members_promotes_a_sysadmin(self):
        members = pm.normalize_members([{"name": "Only member", "role": "member"}])
        self.assertEqual(members[0]["role"], "sysadmin")
        self.assertTrue(members[0]["pinHash"])

    def test_normalize_role(self):
        self.assertEqual(pm.normalize_role("admin"), "sysadmin")
        self.assertEqual(pm.normalize_role("pm"), "pm")
        self.assertEqual(pm.normalize_role("unknown"), "member")


if __name__ == "__main__":
    unittest.main()
