"""Read and atomically replace a single-user JSON habit file."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Dict, List, Optional

from .exceptions import StorageError


def _unique_json_members(pairs):
    """Reject ambiguous duplicate JSON object keys rather than silently dropping data."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


class JSONStorage:
    def __init__(self, file_path: str = "data/habits.json") -> None:
        self.path = Path(file_path)

    def save(self, habits: List[Dict]) -> None:
        """Serialize before touching disk; replace only after a complete temporary write."""
        temp_path = None
        try:
            content = json.dumps(habits, indent=4)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix=f".{self.path.name}.", suffix=".tmp", delete=False
            ) as f:
                temp_path = Path(f.name)
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self.path)
        except (OSError, TypeError, ValueError) as error:
            raise StorageError("Could not save habits. No changes were saved.") from error
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass  # A failed cleanup must not hide the original save error.

    def load(self) -> Optional[List[Dict]]:
        """Return None only for a missing file; an existing empty array is valid."""
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f, object_pairs_hook=_unique_json_members)
        except FileNotFoundError:
            return None
        except (OSError, ValueError, RecursionError) as error:
            raise StorageError("Could not read the habit file. It was not changed.") from error
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise StorageError("Invalid habit data: expected a list of habit objects. File unchanged.")
        return data
