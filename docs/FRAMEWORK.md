# Architecture and extension contract

The shared package has four layers:
1. `client`: read-only Garmin Personal API and safe credential handling.
2. `wellness` and `storage`: normalized allowlisted summaries, atomic JSON storage, 28-day chunks, idempotent merge of dates and hashed activity IDs.
3. `analytics`: calendar-aligned daily rows, rolling windows, monthly HRV and exploratory periodicity.
4. `report` and `charts`: offline HTML with embedded data, SVG charts and CSV.

The standalone CLI uses these layers without any sport-specific dependencies. A separate sport project can install a pinned version of this package and provide its own storage path, FIT adapter, daily metrics, navigation and reports. The canonical schema is version 1, with `hrv`, `wellness`, `activity_history`, `activity_history_ranges` and optional `activities` (caller-owned FIT data). Extension modules must not overwrite common columns.

```python
from recovery_health_dashboard.analytics import daily_series
from recovery_health_dashboard.report import build_payload, write_reports

rows = daily_series(garmin_data, extra_dates=custom_dates, fit_activities=fit_summaries)
# Add sport-specific fields to rows using your own code.
payload = build_payload(rows)
write_reports(payload, private_output_folder,
    extra_panels=[("custom", "Sport metric", "Definition", "units",
                   [("custom_value", "Trend")])],
    extra_cards=[("custom_value", "Sport metric", "units")])
```

`fit_activities` fallback rows use date, duration_min, training_load_peak; they are ignored for already-queried activity dates to avoid double counting. `write_reports` also accepts overview_filename, navigation, brand and overview_title. `charts.render` returns one page for callers managing their own export process.

## KPI conventions

- Date axis is calendar days, not recorded measurements. Daily wellness and HRV retain missing values. Trailing means require measured samples on at least 60% of window days. HRV: 7, 28, 90, 180 and 365 days; other wellness metrics: 7 and 28 days.
- HRV deviation = 100 × (7-day mean / 90-day mean − 1), only when both exist. Garmin's own reported baseline is separate.
- Sleep consistency uses population standard deviation of observed duration over 28 days with the same coverage rule. Sleep score, stress, Body Battery and activity training load are Garmin proprietary measures.
- Activity load and duration: 7/28-day sums only if every day is queried and every recorded activity has the relevant metric. A queried day with no recorded activities contributes zero; unknown coverage/missing metrics are not zero. Manual work, illness, mental stress and unrecorded exercise need not appear as activity load.
- Monthly HRV requires 60% of all calendar nights in the month. Qualified weekly HRV medians need at least four measurements; detrended period scan requires >=90 days, >=13 qualifying weeks, >=60% coverage and at least three candidate cycles. Autocorrelation preserves missing-week gaps. Peaks are exploratory; do not interpret as confirmed physiological cycles.
- Evaluate only within a single person's history; no universal readiness cutoffs, no causal or diagnostic claims. Low HRV alone does not establish excessive fatigue. Look at multiple metrics, context, symptoms and device changes.

## Contribution rules

Never commit personal data, reports, API keys or raw Garmin responses. Tests must use invented data. Use the same common code for all consumers; sport-specific formulas and private analysis stay in their own repositories. Update tests and document any change in a KPI definition or schema compatibility.
