# Habit Tracking Application

A Python Habit Tracking Application, Modular Created for the course , Object-Oriented and Functional Programming with Python at IU International University of Applied Sciences. 
This Application (back-end) provides functionalities for users to define habits, record completions, measure progress, calculate streaks, and save habit data between two sessions via JSON storage. The project exhibits object-oriented programming, functional programming concepts, modular software design, automated testing, and analytics implementation.


**Author**

**Name**: Rusingiza Nshuti Braille


**University**: IU International University of Applied Sciences

**Course**: Object-Oriented and Functional Programming with Python

## Project Description

The Habit Tracking Application is a backend-focused command-line application designed to help users build and monitor habits over time. Users can create habits with different periodicities, mark habits as completed, analyse streaks, and persist their progress between sessions.
The project was developed using Python while applying software engineering principles such as:
-	Object-Oriented Programming (OOP)
-	Functional Programming
-	Modular Software Architecture
-	Persistent Data Storage
-	Automated Unit Testing
-	Analytics and Streak Calculation

The application supports both daily and weekly habits and correctly calculates streaks according to each habit’s periodicity.

## Features

### Habit Management
-	Create new habits
-	Delete habits
-	Mark habits as completed
-	View all tracked habits

### Analytics Features
-	View all currently tracked habits
-	Filter habits by periodicity
-	Calculate the longest streak overall
-	Calculate the longest streak for every habit, shown by name

### Data Persistence
-	Habit data is stored in JSON format
-	Data persists between application sessions, including an intentionally empty list.

### Testing
-	Automated unit tests using pytest
-	Tests for habit management and analytics
-	Tests for daily and weekly streak calculations

### Verify a calendar boundary

From a clean checkout, install pytest and run:

```sh
python -m pip install -r requirements.txt
python -m pytest -q tests/test_habit.py -k iso_week_53
```

These synthetic tests exercise a real edge case. 2020 had ISO week 53: a completion
in week 52 followed by one in week 1 of 2021 is not a two-week streak unless week
53 was also completed. Multiple completions in the same week count once. This
tests weekly calendar arithmetic, not timezone conversion. The CLI and stored
records use local timestamps without timezone offsets; timezone-aware API inputs
are rejected before changing a habit.

## Technologies Used

Python 3.10+:	Main programming language
pytest:	Automated unit testing
JSON:	Persistent data storage
Git & GitHub:	Version control and project hosting

## Object-Oriented Programming Concepts Used:
The project applies several important object-oriented programming concepts:

### Encapsulation
Related data and functionality are grouped together inside classes.
Example:
class Habit:
    def __init__(self, name, periodicity):
        self.name = name
        self.periodicity = periodicity

### Composition
HabitTracker composes the storage layer; the CLI calls the separate analytics functions.
### Modular Design
The application is divided into logically separated modules to improve readability and maintainability.

## Project Structure

```text
habit-tracking-backend/
  habit_tracker/    # domain, storage, tracker, CLI and analytics
  tests/           # synthetic test data in temporary directories
  main.py          # CLI entry point
  requirements.txt
  pytest.ini
  .github/workflows/tests.yml
  data/            # created locally on first run; ignored by Git
```

## Analytics Module

The analytics module was implemented using **functional programming** concepts (pure functions with no side effects) and contains the following functions:

| Function                    | Description                                      |
|-----------------------------|--------------------------------------------------|
| `list_habits()`             | Returns the names of all tracked habits                       |
| `filter_by_periodicity()`   | Filters habits by periodicity (daily/weekly)     |
| `longest_streak_all()`      | Returns the longest streak overall               |
| `longest_streak_per_habit()`| Returns a mapping of each habit name to its longest streak  |

The analytics functions are completely separated from the user interface and storage logic to improve modularity and testability.

---

## Streak Calculation Logic

One of the most important parts of the project is streak calculation.

- **Daily Habits**: Calculated using consecutive calendar days  
- **Weekly Habits**: Calculated using consecutive ISO calendar weeks  

This ensures that weekly habits are not incorrectly evaluated as daily habits.

---

## Synthetic example data and privacy

On the first run, `fixtures.py` creates five fictional example habits with four weeks of history if `data/habits.json` does not exist. An existing empty JSON array remains empty after restart. Tests use synthetic records in temporary directories; no saved personal habit file or screenshots are needed for a clone.

The `data/` directory is ignored by Git. Keep your local habits, backups and temporary save files private; do not force-add them or publish screenshots of real records. Ignore rules only protect untracked files and are not a privacy scanner.

---

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/BrailleNshuti/habit-tracking-backend.git
   cd habit-tracking-backend

2. **Create a virtual environment**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```



## How to Run the Application

```bash
python main.py
```

The application is a single-user, single-process local CLI. End-of-input or
Ctrl-C at input prompts exits the menu without saving a partially entered command. It writes completed
JSON data to a temporary file in the same directory, then replaces the old file
only after a successful write. If a save reports a failure, the previous saved
file and tracker state remain unchanged. A malformed, ambiguous (duplicate JSON keys), or unreadable file produces
an error without resetting it. Each record must have exactly the four saved fields
(`name`, `periodicity`, `created_at`, `completions`); missing or extra fields are
rejected rather than silently discarded. Use `HabitTracker` methods to edit habits;
its returned objects are live Python objects and direct mutation bypasses the
tracker transaction. Save rejects inconsistent or duplicate records before replacing
the file. Keep a backup and inspect or restore the original
file before restarting. This does not claim simultaneous-writer support or
power-loss durability.

The relative storage path is resolved from the working directory. Replacing a symlink path replaces
the link, not its target; use an ordinary file in a directory you control.
Names are trimmed and case-sensitive. The demo accepts naive local dates,
including manually supplied earlier or later dates; it does not enforce a
business date policy.



## How to Run Unit Tests

```bash
python -m pytest -q
```

The suite covers habit analytics, ISO-year boundaries, deletion of all habits,
invalid storage, and injected failures during serialization, temporary-file
creation/write/flush, and replacement. Tests exercise the CLI with temporary data.



## Verify the CLI

Run `python main.py` from a clean checkout to explore the generated fictional fixtures. Choose 4 to list habits, 7 to show streaks and 8 to exit. You can delete every example habit and restart to verify that an empty tracker stays empty.

## Code Quality & Documentation

- Follows Python naming conventions (PascalCase for classes, snake_case for functions/variables)
- Includes docstrings and inline comments
- Uses `.gitignore` to keep the repository clean
- Automated tests are runnable locally and configured in GitHub Actions



## Challenges & Improvements

The biggest challenge was implementing correct streak calculations for both daily and weekly habits. After Phase 2 feedback, the project was significantly improved in modularity, testing quality, and documentation.



## Repository provenance

Original educational coursework by the named project author. Privacy and
correctness maintenance of this source-only release was AI-assisted; subsequent
maintenance commits are not claims of unaided student implementation. Original
attribution remains intact.

## Conclusion

The Habit Tracking Application is coursework for **Object-Oriented and Functional Programming with Python**, demonstrating a small local application rather than a production service.

It demonstrates strong understanding of:
- Object-Oriented Programming
- Functional Programming
- Modular software design
- Persistent JSON storage
- Automated unit testing

**GitHub Repository:** [https://github.com/BrailleNshuti/habit-tracking-backend](https://github.com/BrailleNshuti/habit-tracking-backend)
