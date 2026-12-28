import os
import sys
from pathlib import Path


if __name__ == "__main__":
    lab3_path = Path(__file__).resolve().parent.parent / "laboratory_work_3"
    sys.path.insert(0, str(lab3_path))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "airport_lab4_settings")

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
