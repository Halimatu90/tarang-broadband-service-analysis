from pathlib import Path
exec(Path(__file__).with_name("app").joinpath("dashboard.py").read_text(encoding="utf-8"))