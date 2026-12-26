# Evidence, 2026-12-25 (Chile)

The JSON files store actual outputs/metrics, not placeholder results. No raw territorial data or model checkpoints are duplicated in this repository.

- `forecast_results_20261225.json`: same NDVI holdout for TimesFM 2.5, Chronos T5 small, Chronos 3 tiny, Moirai 2.0 small and two simple baselines. Data from pinned DeltaX-MRV CSV (`data/demo`); upstream data provenance not independently audited. The low minimum area coverage in training (0.2171) and short holdout limit inference. No certification or production readiness implied.
- `scientific_results_20261225.json`: actual AquaCrop-OSPy, official RothC_Py, Banana-N and DSSATTools simulations. RothC numerical output matched the official published reference files (70 annual/equilibrium rows and 828 monthly rows). Other tests are reference/synthetic examples only. Banana-N upstream tests include two mock-history checks; its end-to-end run is also separately executed through our adapter.
- `tradingagents_results_20261225.json`: installed current CLI and checked version/help; verified old Python interface in source. Mocked command-contract unit test is not provider inference.

Reproduce using the pinned source/checkpoints and the dedicated environment files. Obtain source inputs from the listed upstream commits; do not create new territorial data copies in DeltaX-AI. Run benchmark variants separately where their dependencies conflict (Moirai and TimesFM/Chronos).
