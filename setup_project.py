
from pathlib import Path

folders = [
    "config",
    "data/raw",
    "data/processed",
    "data/predictions",
    "database",
    "notebooks",
    "src/data_generation",
    "src/etl",
    "src/features",
    "src/forecasting",
    "src/optimization",
    "src/evaluation",
    "models",
    "api",
    "dashboard",
    "tests",
    "logs",
    "reports",
    "docs",
    ".github/workflows"
]

files = [
    "config/settings.py",
    "database/schema.sql",
    "database/connection.py",
    "api/main.py",
    "dashboard/app.py",
    ".env",
    ".env.example",
    ".gitignore",
    "requirements.txt",
    "README.md",
    "main.py"
]

for folder in folders:
    Path(folder).mkdir(parents=True, exist_ok=True)

    print(f"Folder created: {folder}")

for file in files:
    Path(file).touch(exist_ok=True)

    print(f"File created: {file}")

print("\nATM-CashIQ project setup completed!")
