"""Regression tests use only synthetic records and temporary files."""

import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

import pytest

from habit_tracker import storage as storage_module
from habit_tracker.exceptions import StorageError
from habit_tracker.fixtures import generate_fixtures
from habit_tracker.habit import Habit
from habit_tracker.storage import JSONStorage
from habit_tracker.tracker import HabitTracker


def test_delete_all_and_reopen(tmp_path):
    path = tmp_path / "habits.json"
    storage = JSONStorage(str(path))
    tracker = HabitTracker(storage)
    assert len(tracker.habits) == 5
    for habit in tracker.habits[:]:
        tracker.delete_habit(habit.name)
    assert json.loads(path.read_text(encoding="utf-8")) == []
    assert HabitTracker(storage).habits == []


@pytest.fixture
def saved_tracker(tmp_path):
    path = tmp_path / "habits.json"
    storage = JSONStorage(str(path))
    storage.save([])
    tracker = HabitTracker(storage)
    habit = tracker.add_habit("Synthetic habit", "daily")
    tracker.complete_habit(habit.name, datetime(2026, 1, 1))
    return tracker, habit, path


@pytest.mark.parametrize("operation", ["add", "delete", "complete"])
@pytest.mark.parametrize("phase", ["serialize", "create", "write", "flush", "replace"])
def test_failed_save_preserves_file_and_memory(saved_tracker, monkeypatch, operation, phase):
    tracker, habit, path = saved_tracker
    before_bytes = path.read_bytes()
    before = [h.to_dict() for h in tracker.habits]
    real_temp = storage_module.NamedTemporaryFile

    def fail(*args, **kwargs):
        raise OSError("synthetic I/O failure")

    class PartialWrite:
        def __enter__(self):
            self.file = real_temp(
                mode="w", encoding="utf-8", dir=path.parent, delete=False,
                prefix=f".{path.name}.", suffix=".tmp",
            )
            self.name = self.file.name
            return self

        def write(self, text):
            self.file.write(text[:8])
            self.file.flush()
            raise OSError("synthetic partial write")

        def __exit__(self, *exc):
            self.file.close()

    if phase == "serialize":
        def cannot_serialize(*args, **kwargs):
            raise TypeError("synthetic serialization failure")
        monkeypatch.setattr(storage_module.json, "dumps", cannot_serialize)
    elif phase == "create":
        monkeypatch.setattr(storage_module, "NamedTemporaryFile", fail)
    elif phase == "write":
        monkeypatch.setattr(storage_module, "NamedTemporaryFile", lambda **kw: PartialWrite())
    elif phase == "flush":
        monkeypatch.setattr(storage_module.os, "fsync", fail)
    else:
        monkeypatch.setattr(storage_module.os, "replace", fail)

    with pytest.raises(StorageError, match="No changes were saved"):
        if operation == "add":
            tracker.add_habit("New synthetic habit", "weekly")
        elif operation == "delete":
            tracker.delete_habit(habit.name)
        else:
            tracker.complete_habit(habit.name, datetime(2026, 1, 2))

    assert path.read_bytes() == before_bytes
    assert [h.to_dict() for h in tracker.habits] == before
    assert habit.to_dict() == before[0]
    assert not list(path.parent.glob(".*.tmp"))


def test_successful_completion_updates_returned_habit(saved_tracker):
    tracker, habit, path = saved_tracker
    tracker.complete_habit(habit.name, datetime(2026, 1, 2))
    assert habit.longest_streak() == 2
    reopened = HabitTracker(JSONStorage(str(path)))
    assert reopened.get_habit(habit.name).longest_streak() == 2


@pytest.mark.parametrize("contents", [
    b"invalid JSON",
    b"null",
    b"{}",
    b"[null]",
    b'[{"name":"Synthetic"}]',
    b'[{"name":1,"periodicity":"daily","created_at":"2026-01-01"}]',
    b'[{"name":"Synthetic","periodicity":"daily","created_at":"2026-01-01","completions":"2026-01-01"}]',
    b'[{"name":"Synthetic","periodicity":"daily","created_at":"2026-01-01T10:00:00+00:00"}]',
    b'\xff',
])
def test_bad_files_preserved(tmp_path, contents):
    path = tmp_path / "habits.json"
    path.write_bytes(contents)
    with pytest.raises(StorageError):
        HabitTracker(JSONStorage(str(path)))
    assert path.read_bytes() == contents


def test_duplicate_records_preserved(tmp_path):
    path = tmp_path / "habits.json"
    habit = Habit("Synthetic", "daily")
    storage = JSONStorage(str(path))
    storage.save([habit.to_dict(), habit.to_dict()])
    before = path.read_bytes()
    with pytest.raises(StorageError):
        HabitTracker(storage)
    assert path.read_bytes() == before


def test_mixed_timezone_rejected_before_change(saved_tracker):
    tracker, habit, path = saved_tracker
    before = path.read_bytes()
    completions = list(habit.completions)
    aware = datetime(2026, 1, 2, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="timezone"):
        tracker.complete_habit(habit.name, aware)
    with pytest.raises(ValueError, match="timezone"):
        habit.add_completion(aware)
    assert habit.completions == completions
    assert path.read_bytes() == before


def test_fixture_uses_supplied_clock():
    now = datetime(2026, 1, 28, 7)
    habits = generate_fixtures(now)
    assert habits == generate_fixtures(now)
    assert all(h.created_at <= min(h.completions) for h in habits)
    assert all(max(h.completions) <= now for h in habits)


def test_cli_corrupt_file_diagnostic(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "habits.json"
    original = b"invalid JSON"
    path.write_bytes(original)
    main = Path(__file__).resolve().parents[1] / "main.py"
    result = subprocess.run(
        [sys.executable, str(main)], cwd=tmp_path, capture_output=True, text=True,
        input="8\n", timeout=10,
    )
    assert result.returncode == 1
    assert "Error: Could not read the habit file" in result.stderr
    assert "Traceback" not in result.stderr
    assert path.read_bytes() == original


def test_cli_empty_file_survives_exit(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "habits.json"
    path.write_text("[]", encoding="utf-8")
    main = Path(__file__).resolve().parents[1] / "main.py"
    result = subprocess.run(
        [sys.executable, str(main)], cwd=tmp_path, capture_output=True, text=True,
        input="4\n8\n", timeout=10,
    )
    assert result.returncode == 0
    assert "All habits: []" in result.stdout
    assert path.read_text(encoding="utf-8") == "[]"


def test_cli_add_complete_delete_restart(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "habits.json"
    path.write_text("[]", encoding="utf-8")
    main = Path(__file__).resolve().parents[1] / "main.py"

    def run(commands):
        return subprocess.run(
            [sys.executable, str(main)], cwd=tmp_path, capture_output=True,
            text=True, input=commands, timeout=10,
        )

    result = run("1\nSynthetic CLI\ndaily\n2\nSynthetic CLI\n8\n")
    assert result.returncode == 0
    assert "Habit added." in result.stdout and "Completion added." in result.stdout
    reopened = HabitTracker(JSONStorage(str(path)))
    assert reopened.get_habit("Synthetic CLI").longest_streak() == 1
    result = run("3\nSynthetic CLI\n8\n")
    assert result.returncode == 0 and "Habit deleted." in result.stdout
    assert json.loads(path.read_text(encoding="utf-8")) == []
    result = run("4\n8\n")
    assert result.returncode == 0 and "All habits: []" in result.stdout


def test_reload_corrupt_data_preserves_memory(saved_tracker):
    tracker, habit, path = saved_tracker
    before = habit.to_dict()
    path.write_bytes(b"broken")
    with pytest.raises(StorageError):
        tracker.load()
    assert [h.to_dict() for h in tracker.habits] == [before]
    assert path.read_bytes() == b"broken"


@pytest.mark.parametrize("contents", [
    b'[{"name":"Synthetic A","name":"Synthetic B","periodicity":"daily","created_at":"2026-01-01T00:00:00","completions":[]}]',
    b'[{"name":"Synthetic","periodicity":"daily","created_at":"2026-01-01T00:00:00","completions":[],"completions":["2026-01-02T00:00:00"]}]',
])
def test_duplicate_json_members_are_rejected_without_overwrite(tmp_path, contents):
    path = tmp_path / "habits.json"
    path.write_bytes(contents)
    with pytest.raises(StorageError, match="Could not read the habit file"):
        HabitTracker(JSONStorage(str(path)))
    assert path.read_bytes() == contents


def test_reload_duplicate_json_members_preserves_memory(saved_tracker):
    tracker, habit, path = saved_tracker
    before = habit.to_dict()
    contents = b'[{"name":"Synthetic A","name":"Synthetic B","periodicity":"daily","created_at":"2026-01-01T00:00:00","completions":[]}]'
    path.write_bytes(contents)
    with pytest.raises(StorageError, match="Could not read the habit file"):
        tracker.load()
    assert [h.to_dict() for h in tracker.habits] == [before]
    assert path.read_bytes() == contents


@pytest.mark.parametrize("change", ["missing_completions", "extra_field"])
def test_unsupported_schema_rejected_without_overwrite(saved_tracker, change):
    tracker, habit, path = saved_tracker
    before = habit.to_dict()
    record = dict(before)
    if change == "missing_completions":
        del record["completions"]
    else:
        record["future_field"] = "fictional"
    contents = json.dumps([record]).encode("utf-8")
    path.write_bytes(contents)
    with pytest.raises(StorageError, match="Invalid habit record"):
        HabitTracker(JSONStorage(str(path)))
    with pytest.raises(StorageError, match="Invalid habit record"):
        tracker.load()
    assert habit.to_dict() == before
    assert path.read_bytes() == contents


@pytest.mark.parametrize("mutation", ["duplicate", "periodicity", "timestamp", "blank_name"])
def test_save_rejects_mutated_invalid_state(saved_tracker, mutation):
    tracker, habit, path = saved_tracker
    before = path.read_bytes()
    if mutation == "duplicate":
        tracker.habits.append(habit)
    elif mutation == "periodicity":
        habit.periodicity = "hourly"
    elif mutation == "timestamp":
        habit.completions.append(datetime(2026, 1, 2, tzinfo=timezone.utc))
    else:
        habit.name = " "
    with pytest.raises(StorageError, match="Invalid habit state"):
        tracker.save()
    assert path.read_bytes() == before
    assert HabitTracker(JSONStorage(str(path))).get_habit("Synthetic habit").longest_streak() == 1


@pytest.mark.parametrize("commands", ["", "1\n", "1\nUnfinished\n"])
def test_cli_eof_exits_cleanly_with_no_partial_command(tmp_path, commands):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "habits.json"
    path.write_bytes(b"[]")
    result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "main.py")],
                            cwd=tmp_path, input=commands, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0
    assert "Goodbye!" in result.stdout and "Traceback" not in result.stderr
    assert path.read_bytes() == b"[]"


@pytest.mark.parametrize("commands", [[], ["1"], ["1", "Unfinished"]])
def test_cli_keyboardinterrupt_is_clean(saved_tracker, monkeypatch, capsys, commands):
    from habit_tracker.cli import HabitCLI
    tracker, _, path = saved_tracker
    before = path.read_bytes()
    responses = iter(commands)
    def interrupted_input(prompt):
        try:
            return next(responses)
        except StopIteration:
            raise KeyboardInterrupt
    monkeypatch.setattr("builtins.input", interrupted_input)
    HabitCLI(tracker).run()
    assert "Goodbye!" in capsys.readouterr().out
    assert path.read_bytes() == before


def test_cli_bad_name_friendly(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "habits.json"
    path.write_bytes(b"[]")
    result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "main.py")],
                            cwd=tmp_path, input="1\n \ndaily\n8\n", capture_output=True, text=True, timeout=10)
    assert result.returncode == 0
    assert "Error: Habit name must not be empty." in result.stdout
    assert "Unexpected error" not in result.stdout
    assert path.read_bytes() == b"[]"


def test_deep_malformed_json_is_rejected_without_overwrite(tmp_path):
    path = tmp_path / "habits.json"
    contents = b"[" * 5000 + b"]" * 5000
    path.write_bytes(contents)
    with pytest.raises(StorageError):
        HabitTracker(JSONStorage(str(path)))
    assert path.read_bytes() == contents


@pytest.mark.parametrize("name", [None, 5, " "])
def test_invalid_add_name_leaves_saved_state_unchanged(saved_tracker, name):
    tracker, _, path = saved_tracker
    before = path.read_bytes()
    with pytest.raises(ValueError):
        tracker.add_habit(name, "daily")
    assert path.read_bytes() == before
