# Evidence, 2026-12-25 (Chile)

The JSON files store actual outputs/metrics, not placeholder results. No raw territorial data or model checkpoints are duplicated in this repository.

- `scientific_results_20261225.json`: actual AquaCrop-OSPy, official RothC_Py, Banana-N and DSSATTools simulations. RothC numerical output matched the official published reference files (70 annual/equilibrium rows and 828 monthly rows). Other tests are reference/synthetic examples only. Banana-N upstream tests include two mock-history checks; its end-to-end run is also separately executed through our adapter.
- `tradingagents_results_20261225.json`: installed current CLI and checked version/help; verified old Python interface in source. Mocked command-contract unit test is not provider inference.

Reproduce using the pinned source/checkpoints and the dedicated environment files. Obtain source inputs from the listed upstream commits; do not create new territorial data copies in DeltaX-AI. Run benchmark variants separately where their dependencies conflict (Moirai and TimesFM/Chronos).

- `simple_results_20261225.json`: 139 samples of SNU's independent SIMPLE tomato reference; numerical agreement, not a validation of the original complete model (water stress is disabled).
- `coffee_linked_results_20261225.json`: reused verified previous native runs for CAF2021, DynACof, CR2024 and Embrapa 2025. The adapter checked both pinned paired-scenario summaries (4 scenarios each; 485 days each; CAF 172 variables, DynACof 162 full sun/249 shade). Run metadata and declared artifact digests were checked, but the original large artifacts were not re-downloaded or reexecuted. Not whole-cooperative estimates.
- `forecast_territories.json`: seven methods on the published series of the DeltaX-MRV master (NDVI, 6 hidden months, up to 3 periods per territory, at least 24 training months). It is the only forecast comparison: the earlier one used a sample that no longer exists. `better_than_seasonal_naive` counts the cases that improve on repeating the same month of the previous year.
