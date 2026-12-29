---
source_file: "apps/api/app/workflows/decision_logs.py"
type: "code"
community: "Community 10"
location: "L80"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_10
---

# compute_signal_calibration()

## Connections
- [[BucketCalibrationRow]] - `calls` [EXTRACTED]
- [[DecisionLogEntry]] - `references` [EXTRACTED]
- [[SignalCalibrationResponse]] - `references` [EXTRACTED]
- [[decision_logs.py]] - `contains` [EXTRACTED]
- [[get_signal_calibration()]] - `calls` [INFERRED]
- [[test_decision_logs_and_signal_calibration_eu_ai_act_safe()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_10