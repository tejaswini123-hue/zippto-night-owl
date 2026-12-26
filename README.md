# Zippto Night Owl: should midnight delivery stay?

- Report and CFO memo: [report.pdf](report.pdf)
- Live dashboard: https://zippto-night-owl-iqscwk9plhfqhaghdxlfdy.streamlit.app
- SQL: [cleaning](01_clean.sql), [12 questions](02_questions.sql), [unit economics](03_unit_economics.sql)

## Reproduce
Unzip the competition dataset into a folder, then:

    pip install -r requirements.txt
    python build.py path/to/raw
    python experiment.py
    python extras.py
    python verify.py path/to/raw
    python report.py
    streamlit run app.py

SQL runs on SQLite. `orders_clean.csv.gz` and `store_nights.csv` are the cleaned data used by the dashboard.
The report builder expects the DejaVu fonts at the Linux path in report.py.
