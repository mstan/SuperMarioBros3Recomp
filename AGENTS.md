# Agent Validation Rule

Do not declare a rendering, gameplay, or runtime bug fixed until the exact
reported repro has been validated in this worktree.

For nesrecomp game projects, prefer the built-in TCP debug server for validation:

- Use TCP commands to load the requested savestate or frame state.
- Use TCP input commands (`set_input`, `press`, `clear_input`) to drive the repro.
- Use TCP screenshots to capture the before and after states.
- Record the observed bad condition before the fix and the corrected condition
  after the fix. If the bug involves a hang or softlock, validate forward
  progress with frame/RAM/runtime-fault/TCP observations, not only a still image.

A successful compile is not validation. A plausible code change is not validation.
Do not hand the task back as fixed until the evidence shows the reported symptom
is gone.
