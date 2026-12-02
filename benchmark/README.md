# Benchmark

scripts/ holds the runners, artifacts/ the raw output (git-ignored),
results/ the committed summaries. See the root README for commands.

Each run should capture the model revision, serving stack, hardware,
concurrency, prompt workload, generation limits, and software versions.
Do not compare runs with different hardware or generation settings as if they
were equivalent.
