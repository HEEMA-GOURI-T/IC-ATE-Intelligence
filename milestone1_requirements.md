# IC-ATE Intelligence: Milestone 1 (revision 2)

All data, limits and test times are **simulated or illustrative**. No hardware or production data is involved.

## 1. Industry problem
ATE produces large result sets. Engineers need to know how many parts passed, which tests and wafer regions fail, whether results are stable, and what to investigate, without manual spreadsheet work.

## 2. Objectives
Import or generate test data, compute verified yield and statistics, show wafer and time patterns, suggest investigations, and report with the data source clearly marked.

## 3. Requirements
| ID | Requirement | Accepted when |
|---|---|---|
| R1 | Seeded generator with injected patterns | Same seed gives identical data |
| R2 | STDF V4, CSV, Excel import | Counts reconcile; nothing silently dropped |
| R3 | Validation and normalization | Bad rows listed with a reason |
| R4 | First-pass, final, wafer, test, bin yield | Matches hand calculation |
| R5 | Statistics, Cp/Cpk, correlation | Matches NumPy/SciPy reference |
| R6 | Wafer map with die drill-down | Real X/Y; missing X/Y is reported |
| R7 | Pareto, temperature, SPC, diagnosis | Finds the injected patterns |
| R8 | Test-time comparison | Shows time saved and lost detections |
| R9 | SQLite storage; PDF, Excel, CSV reports | Data source printed on every report |

Non-functional: Python 3.11+, type hints, logging, streaming import, core logic independent of the UI. Targets to be measured: 1 million measurements imported in under 2 minutes; 80% coverage of `core/`.

**DUT:** a simulated bipolar-input op amp with a shutdown pin, on +/-5 V. Tests and limits are in `config/test_specifications.yaml`; the shutdown pin gives a genuine leakage test.

## 4. Data architecture
`file or generator -> raw records -> validation -> normalized tables -> analytics -> UI and reports`

One measurement is identified by dataset, lot, wafer, die, attempt, temperature, site and test number. A die is (lot, wafer, X, Y); repeat insertions are attempts, not new devices. Different temperatures are separate test steps, not retests.

## 5. STDF processing
- Read the 4-byte header (length, type, subtype) record by record. FAR must be first and gives byte order and version.
- Records: FAR, MIR, MRR, SDR, WIR, WRR, PIR, PRR, PTR, FTR, TSR. Others are counted as unsupported.
- Link results to a part by head and site between its PIR and PRR, because sites interleave.
- PTR limits and units omitted after the first record of a test are carried forward, following OPT_FLAG.
- Honor TEST_FLG and PARM_FLG: invalid results stay invalid, and limit equality follows the flags.
- PRR flags and part ID or coordinates identify retests. X or Y of -32768 means missing.
- Candidate library: pystdf. Its Python 3.11 compatibility must be checked in Milestone 3 before it is chosen.

## 6. Dataset generation
value = nominal + lot + wafer + radial gradient + die noise + temperature coefficient x (T - 25) + site offset + instrument noise.
Injected, labeled patterns: edge-ring failures, a local cluster, excess variance, mean shift, temperature-sensitive group, raised leakage. The injected truth is stored separately to score diagnosis.

## 7. Yield
- First-pass = dies passing on attempt 1 / dies tested.
- Final = dies passing on last attempt / dies tested.
- Wafer yield = the same, per wafer.
- Test pass rate = valid passing results / valid results for that test.
- Bin share = dies in bin / dies tested.
Invalid or incomplete dies count as not passed and are shown separately.

## 8. Statistics
Mean, median, mode (discrete data only), variance (n-1), percentiles, IQR and robust z-score outliers. Pearson and Spearman correlation on paired dies. Cp = (USL-LSL)/(6 sigma); Cpk = min(USL-mean, mean-LSL)/(3 sigma), with within-subgroup sigma. Pp/Ppk use overall sigma. One-sided limits give only the one-sided index. Flag n < 30, zero sigma, non-normal or unstable data.

## 9. Wafer map
Die centers from X, Y and die pitch, drawn in a 200 mm circle. Layers: pass/fail, bin, test value, category. Click a die to see all attempts. STDF lacking pitch gives an index-grid view.

## 10. SPC
Subgroup = 5 sites or parts taken together, in time order, for X-bar/R; I-MR for one value per period (such as wafer mean). Limits come from a chosen baseline, separate from spec limits. Rules: point beyond 3 sigma; 8 on one side; 6 rising or falling. Without a valid time order or subgroup, no stability verdict is given.

## 11. Failure diagnosis
Pareto, wafer and site comparison, edge-versus-center yield, spatial clusters of failing neighbors, temperature drift and correlation. Each finding shows its evidence and a next check, for example "one site fails more: inspect its contactor and calibration". Findings are hypotheses, not root causes. Machine learning is optional and comes later.

## 12. Technology stack
Streamlit, Plotly, pandas, NumPy, SciPy, SQLAlchemy/SQLite, Pydantic, PyYAML, ReportLab, openpyxl, pytest, coverage.

## 13. Database
| Table | Key links |
|---|---|
| dataset | source type, file hash, import status |
| dut, test_program | dataset |
| wafer | dataset, lot |
| die | wafer, X, Y |
| test_definition | program, number, unit, limits |
| device_result | die, attempt, temperature, site, bins, pass |
| measurement | device_result, test_definition, value, flags |
| failure | measurement or device_result, category |
| bin_info, analysis_history, report_history | dataset |

## 14. Software architecture
Your folder tree is adopted: `app/` (UI only), `core/` (engines), `analytics/`, `visualization/`, `reporting/`, `database/`. Dependencies point from the UI inward. One change: binning and limit rules are read from `config/`.

## 15. UI design
Dark navy background, charcoal panels, cyan accents; status shown by color and text.
```
| Logo v0.1 | dataset | SIMULATED | wafer W03 | status    |
| Sidebar   | KPI  | KPI  | KPI  | first-pass | final    |
| (18 pages)| yield trend        | pass/fail donut        |
|           | wafer performance  | alerts, recent imports |
```
| Page | Operation |
|---|---|
| Overview | KPIs and alerts for the active dataset |
| Data import | Upload or generate, preview, warnings, confirm |
| STDF explorer | Searchable records and record counts |
| DUT information | Lot, wafer, program, site, conditions |
| Parameter analysis | Pick test and filters; histogram, box, table |
| Yield | All yield types with drill-down |
| Wafer map | Layer selector and die detail |
| Statistics | Summary, violin, density, outliers |
| Capability | Indices, limits, warnings |
| Pareto | Filtered counts and cumulative percent |
| Correlation | Matrix; click a cell for scatter |
| Temperature | Drift and yield by temperature |
| SPC | Charts and rule violations |
| Diagnosis | Evidence and next checks |
| Optimization | Reorder tests; compare time and detections |
| Reports | Preview and export |
| History | Past imports and analyses |
| Settings | Rules, display, database, logging |

## 16. Validation
Hand-built reference sets for yield, retest, duplicates, Cpk and SPC limits; boundary, missing, NaN, zero-sigma and empty cases; small STDF files with known contents, both byte orders, truncated and unsupported records; injected-pattern detection.

## 17. Roadmap
The 19 milestones in your brief, unchanged. Each ends with code, tests and a run guide.

## 18. Demonstration
Generate lots, import an STDF file, check counts, show yield, open the wafer map, follow the Pareto to a parameter, show capability and SPC, compare temperatures, review a diagnosis, compare test sequences, export a PDF.
