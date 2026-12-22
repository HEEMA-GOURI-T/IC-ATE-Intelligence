Semiconductor IC test simulation, data analysis and yield dashboard for a simulated op amp.

All generated data is simulated and all limits and test times are illustrative. No hardware, silicon results or vendor datasheet values are used. This is a core build of a larger design.

Features
Seeded simulator: 16 tests, wafer coordinates, noise, temperature drift
Injected faults: offset failures at the wafer edge, a leakage cluster on wafer W03, and simulated contact faults that are retested
Import: STDF V4 (partial), CSV, Excel
Inclusive limit checking and hard binning
First-pass, final and wafer yield
Failure Pareto, wafer map with die detail, Pp/Ppk, Pearson correlation
Individuals control chart of wafer means, temperature comparison
CSV and Excel export, SQLite save
Quick start

Written for Python 3.11 or newer.

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest
streamlit run app/main.py
Project layout
app/main.py       dashboard
core/engine.py    simulator, limits, bins, yield, capability, SPC limits
core/stdf.py      STDF reader
config/           test specification (YAML)
tools/            specification checker
tests/            unit tests
docs/             design document (describes the full target, not only what is built)
Using the dashboard
In the sidebar, choose Simulated (set wafers, temperature, seed) or Upload file.
Check yield and the Pareto, then open a die on the wafer map.
Pick a test on the Parameters tab; the SPC tab follows that choice.
Export results from the Export tab. Saving to SQLite replaces the earlier saved table.
Input format for CSV and Excel

One row per die, attempt and test:

wafer,x,y,attempt,test_id,name,unit,category,value,lsl,usl
W01,4,5,1,T020,offset_voltage,mV,parametric,1.2,-3,3

Leave lsl or usl empty for a one-sided limit. An empty value marks an invalid result.

Calculations
Item	Definition
Pass	LSL <= value <= USL
First-pass yield	dies passing on attempt 1 / dies tested
Final yield	dies passing on last attempt / dies tested
Pp	(USL - LSL) / (6 x overall sigma)
Ppk	min(USL - mean, mean - LSL) / (3 x overall sigma)
Control limits	mean of wafer means +/- 2.66 x average moving range

Hard bins: 1 pass, 2 functional, 3 parametric, 4 current/leakage, 5 multiple failures, 6 invalid/retest.

Limitations
The STDF reader handles FAR, WIR, PIR, PTR and PRR only, and is tested on one small synthetic file.
Imported STDF failures are all treated as parametric.
Tester bin numbers and PRR retest flags are not read; bins are recalculated, and repeats are matched by wafer and X/Y.
Skipped tests are not detected.
Pp/Ppk is a device-level measure that assumes normality; it is not a validated process Cpk.
File upload through the dashboard has not been tested.
