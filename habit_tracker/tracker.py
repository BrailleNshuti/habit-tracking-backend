from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import List, Optional

from .exceptions import DuplicateHabitError, HabitError, HabitNotFoundError, StorageError
from .fixtures import generate_fixtures
from .habit import Habit, Periodicity
from .storage import JSONStorage


class HabitTracker:
    """
    Manages multiple Habit objects.

    Responsibilities:
    - create and delete habits
    - record habit completions
    - load and save habits using JSONStorage
    - auto-generate predefined habits + 4 weeks of data if the storage file is missing
    """

    def __init__(self, storage: JSONStorage) -> None:
        self.storage = storage
        self.habits: List[Habit] = []
        self.load()

    def add_habit(self, name: str, periodicity: Periodicity) -> Habit:
        if not isinstance(name, str):
            raise ValueError("Habit name must be text.")
        name_clean = name.strip()
        if any(h.name == name_clean for h in self.habits):
            raise DuplicateHabitError(f"Habit '{name_clean}' already exists.")

        habit = Habit(name=name_clean, periodicity=periodicity)
        self._persist([*self.habits, habit])
        self.habits.append(habit)
        return habit

    def delete_habit(self, name: str) -> None:
        name_clean = name.strip()
        remaining = [h for h in self.habits if h.name != name_clean]
        if len(remaining) == len(self.habits):
            raise HabitNotFoundError(f"Habit '{name_clean}' not found.")
        self._persist(remaining)
        self.habits = remaining

    def complete_habit(self, name: str, when: Optional[datetime] = None) -> None:
        habit = self.get_habit(name)
        updated = replace(habit, completions=list(habit.completions))
        updated.add_completion(when)
        self._persist([updated if h is habit else h for h in self.habits])
        habit.completions = updated.completions

    def get_habit(self, name: str) -> Habit:
        name_clean = name.strip()
        for h in self.habits:
            if h.name == name_clean:
                return h
        raise HabitNotFoundError(f"Habit '{name_clean}' not found.")

    def save(self) -> None:
        """Persist habits to JSON storage."""
        self._persist(self.habits)

    def _persist(self, habits: List[Habit]) -> None:
        try:
            records = [h.to_dict() for h in habits]
            validated = [Habit.from_dict(record) for record in records]
            if len({habit.name for habit in validated}) != len(validated):
                raise ValueError("Duplicate habit names")
            if [habit.to_dict() for habit in validated] != records:
                raise ValueError("Invalid habit state after normalization")
        except (AttributeError, KeyError, TypeError, ValueError, HabitError) as error:
            raise StorageError("Invalid habit state. No changes were saved.") from error
        self.storage.save(records)

    def load(self) -> None:
        """
        Load habits from JSON storage.
        Only a missing file generates fixtures; an empty list stays empty.
        """
        data = self.storage.load()
        if data is None:
            habits = generate_fixtures()
            self._persist(habits)
        else:
            try:
                habits = [Habit.from_dict(d) for d in data]
                if len({h.name for h in habits}) != len(habits):
                    raise ValueError("Duplicate habit names")
            except (KeyError, TypeError, ValueError, HabitError) as error:
                raise StorageError("Invalid habit record. File unchanged.") from error
        self.habits = habits