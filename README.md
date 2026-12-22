# IC-ATE Intelligence (core build)
All generated data is SIMULATED with illustrative limits.

    pip install -r requirements.txt
    python -m pytest
    streamlit run app/main.py

Included: seeded op-amp simulator, STDF V4 subset (FAR, WIR, PIR, PTR, PRR), CSV/Excel import,
inclusive limits and hard bins, first-pass/final yield, Pareto, wafer map, Pp/Ppk, correlation,
individuals chart, temperature comparison, SQLite and Excel/CSV export.

Not included: PDF report, X-bar/R and run rules, test-time optimization, failure diagnosis,
soft bins, FTR/TSR/MIR parsing, full database schema, final report and interview pack.

Limitations: the STDF reader is tested only on a small synthetic file. Missing (skipped) tests
are not detected, and PRR retest flags are not read (repeats are matched by wafer and X/Y).
