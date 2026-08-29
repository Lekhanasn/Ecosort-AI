from pathlib import Path
root=Path(__file__).resolve().parent
required=[root/'app'/'app.py',root/'templates'/'index.html',root/'static'/'style.css',root/'static'/'app.js',root/'data'/'waste_rules.json']
missing=[str(p) for p in required if not p.exists()]
if missing:
    print("Missing files:")
    print("\n".join(" - "+p for p in missing))
    raise SystemExit(1)
print("EcoSort AI project structure is OK.")
print(r"Run: .\venv\Scripts\python.exe app\app.py")
