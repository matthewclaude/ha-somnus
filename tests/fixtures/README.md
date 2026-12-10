# Test fixtures

- `state_real.json`: a real `GET /api/state` response recorded from a single-zone
  ("One Bed") pad on 2026-12-10. Not edited. Note `target_t` 25.56: real pads
  can hold off-grid values.
- `state_null_current.json`: synthetic. Same shape, with `current_t: null` as the
  API spec allows before the pad's first sensor reading.
- `state_dual_alerts.json`: synthetic. Sides differ (as on a dual-zone pad),
  side1 has `is_wl_low: true`, and `error: true`. No real dual-zone pad or real
  alert response was available when this was written.
