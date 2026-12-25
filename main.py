"""
main.py

Entry point for the Habit Tracker application.

This script puts together the main components:
- JSONStorage: persistence layer (JSON file)
- HabitTracker: core application logic (manages habits)
- HabitCLI: command-line interface for user interaction

Run:
    python main.py
"""

import sys

from habit_tracker.storage import JSONStorage
from habit_tracker.tracker import HabitTracker
from habit_tracker.cli import HabitCLI
from habit_tracker.exceptions import StorageError


def main() -> int:
    """
    Start the Habit Tracker application.

    Creates storage, loads/initializes habits through HabitTracker,
    and launches the interactive CLI menu.
    """
    storage = JSONStorage("data/habits.json")
    try:
        tracker = HabitTracker(storage)
    except StorageError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    cli = HabitCLI(tracker)
    cli.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())