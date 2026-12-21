# Model artifacts (local only)

Execute Notebook 04 first to regenerate `models/step04/best_model.joblib` and the candidate model bundles; Notebook 05 generates the TTL-ablation bundle under `models/step05/`.

Do not download or load untrusted joblib/pickle files: they may execute code during deserialization. This repository documents a reproducible offline workflow and does not require distributing binaries. The selected model’s configuration and evaluation are documented in [the model card](../docs/MODEL_CARD.md) and [aggregate results](../reports/benchmark/). Refit before inference; align dataset and software versions.
