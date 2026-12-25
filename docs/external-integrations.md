# External integrations
Adapters are initial implementations, not validated inference.
- TimesFM 2.5: https://github.com/google-research/timesfm
- Chronos T5 small: https://github.com/amazon-science/chronos-forecasting
- TradingAgents: https://github.com/TauricResearch/TradingAgents
Install upstream dependencies in separate environments; verify code and weights licenses, pin revisions before reproducible benchmarks. TradingAgents requires configured providers and data sources; no paid calls authorized. Moirai and remaining scientific models pending.
Baseline unit tests: 3 passed locally using retrieved source, 2026-12-25. No external inference executed.
