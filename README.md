# Zippto Night Owl: should midnight delivery stay?

- Report and CFO memo: [report.pdf](report.pdf)
- Live dashboard: ADD LINK
- SQL: [sql/](sql/)

## Reproduce
Unzip the competition dataset into a folder, then:

    pip install -r requirements.txt
    python build.py path/to/raw
    python experiment.py
    python extras.py
    python verify.py path/to/raw
    python report.py
    streamlit run app.py

SQL runs on SQLite. `data/` holds the cleaned order table used by the dashboard.
The report builder expects the DejaVu fonts at the Linux path in report.py.
