"""Read-only access to Oparel Anomaly's ``sketches.sqlite`` time memory for the row counts.

Oparel never writes this store and never imports ``oparel_anomaly``. The store is opened with
SQLite's ``mode=ro`` and ``query_only`` only when the browser was started with ``--anomaly``.
When the store is missing, the browser falls back to the 14-day sparkline of the
``<graph>.signals.json`` sidecars and says so (``source: "signals"``).

Read contract (``oparel.anomaly.sketches`` as written by Oparel Anomaly): tables ``runs``,
``observations`` and ``ignored_windows`` with the columns in ``_REQUIRED_COLUMNS``. Later runs
supersede earlier observations of the same bucket; the highest ``observations.id`` wins.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Collection, Mapping
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from oparel.anomaly_signals import AnomalySignalsError, LoadedAnomalySignals, ObjectAnomalySignal

PULSE_CONTRACT_VERSION = "oparel.anomaly.pulse.v0.1"
SKETCH_STORE_NAME = "sketches.sqlite"
DEFAULT_PULSE_DAYS = 90
MAX_PULSE_DAYS = 3660
MAX_PULSE_ROWS = 250_000

_REQUIRED_COLUMNS = {
    "runs": {"run_id", "observed_at", "graph_name", "graph_revision", "physical_revision"},
    "observations": {
        "id", "run_id", "observed_at", "bucket_date", "graph_name", "object_id", "field_name",
        "upstream_object_id", "metric", "value", "distribution_json", "origin", "is_estimate",
    },
    "ignored_windows": {"object_id", "metric", "bucket_date", "reason"},
}

ObjectKey = tuple[str, str]  # (graph, object_id)
# graph, object, field, upstream, metric, bucket, value, distribution_json, origin, is_estimate
_Row = tuple[str, str, str | None, str | None, str, str, float | None, str | None, str, int]


def parse_pulse_days(raw: str | None) -> int | None:
    """``None`` means all history; otherwise a bounded day count."""
    if raw is None or raw == "":
        return DEFAULT_PULSE_DAYS
    if raw == "all":
        return None
    try:
        days = int(raw)
    except ValueError as exc:
        raise AnomalySignalsError(
            "invalid_pulse_window", "days must be a number or 'all'."
        ) from exc
    if not 1 <= days <= MAX_PULSE_DAYS:
        raise AnomalySignalsError(
            "invalid_pulse_window", f"days must be between 1 and {MAX_PULSE_DAYS}."
        )
    return days


def pulse_overview(
    anomaly_dir: Path,
    objects: Mapping[ObjectKey, Mapping[str, object]],
    signals: LoadedAnomalySignals,
    *,
    days: int | None,
) -> dict[str, object]:
    """Row-volume series for every in-scope object that has anomaly data."""
    store = anomaly_dir / SKETCH_STORE_NAME
    series: dict[ObjectKey, list[list[object]]] = {}
    snapshots: dict[ObjectKey, list[list[object]]] = {}
    tracked: dict[ObjectKey, set[str]] = {}
    window: tuple[str | None, str | None] = (None, None)
    truncated = False
    if store.is_file():
        with closing(_connect(store)) as connection:
            cutoff, latest = _window(connection, days)
            window = (cutoff, latest)
            # Scope is applied in SQL before the cap, so out-of-scope objects in a shared store
            # can neither crowd out in-scope history nor mark it truncated.
            rows, truncated = _latest_buckets(
                connection, cutoff, metric="rows", table_level=True, scope=objects.keys()
            )
            for graph, object_id, _, _, _, bucket, value, _, _, _ in rows:
                if (graph, object_id) in objects:
                    series.setdefault((graph, object_id), []).append([bucket, value])
            snapshot_rows, snapshots_truncated = _snapshots(
                connection, cutoff, scope=objects.keys()
            )
            truncated = truncated or snapshots_truncated
            for graph, object_id, observed_at, value, estimate in snapshot_rows:
                if (graph, object_id) in objects:
                    snapshots.setdefault((graph, object_id), []).append(
                        [observed_at, value, bool(estimate)]
                    )
            for graph, object_id, field, upstream, metric in connection.execute(
                "SELECT DISTINCT graph_name, object_id, field_name, upstream_object_id, metric "
                "FROM observations WHERE bucket_date IS NULL OR ? IS NULL OR bucket_date >= ?",
                (cutoff, cutoff),
            ):
                if (graph, object_id) in objects:
                    tracked.setdefault((graph, object_id), set()).add(
                        ":".join(part for part in (metric, field, upstream) if part)
                    )
    source = "sketches" if store.is_file() else "signals"
    entries = []
    for key in sorted(objects, key=lambda item: (item[0], str(objects[item].get("label")))):
        signal = _signal(signals, key)
        points = series.get(key) or ([] if store.is_file() else _sparkline_points(signals, key))
        if not points and not snapshots.get(key) and signal is None:
            continue
        entries.append({
            **_identity(key, objects[key]),
            **_signal_summary(signal, signals, key),
            "metrics_tracked": len(tracked.get(key, ())),
            "points": points,
            "snapshots": snapshots.get(key, []),
        })
    coverage = _aggregate_coverage(signals)
    return {
        "contract_version": PULSE_CONTRACT_VERSION,
        "coverage": coverage,
        "source": source,
        "window": {"days": days, "from": window[0], "to": window[1]},
        "truncated": truncated,
        "objects": entries,
        "untracked_objects": len(objects) - len(entries),
        "stale_graphs": list(signals.stale_graphs),
        "missing_graphs": list(signals.missing_graphs),
        "observed_at": signals.latest_observed_at,
    }


def _connect(path: Path) -> sqlite3.Connection:
    try:
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        connection.execute("PRAGMA query_only = ON")
        tables = {
            name: {row[1] for row in connection.execute(f"PRAGMA table_info({name})")}
            for name in _REQUIRED_COLUMNS
        }
    except sqlite3.Error as exc:
        raise AnomalySignalsError(
            "invalid_anomaly_sketches",
            f"Anomaly sketch store could not be read ({type(exc).__name__}).",
        ) from exc
    missing = [
        f"{table}.{column}"
        for table, columns in _REQUIRED_COLUMNS.items()
        for column in sorted(columns - tables[table])
    ]
    if missing:
        connection.close()
        raise AnomalySignalsError(
            "unsupported_anomaly_sketches",
            f"Anomaly sketch store lacks required columns: {', '.join(missing[:5])}.",
        )
    return connection


def _window(connection: sqlite3.Connection, days: int | None) -> tuple[str | None, str | None]:
    # The window ends at the newest dated bucket or snapshot run, whichever is later, so
    # tables without a date column stay inside the shared chart domain in mixed stores.
    newest_bucket, newest_snapshot = connection.execute(
        "SELECT MAX(bucket_date), MAX(CASE WHEN bucket_date IS NULL "
        "THEN substr(observed_at, 1, 10) END) FROM observations"
    ).fetchone()
    candidates = [value for value in (newest_bucket, newest_snapshot) if value is not None]
    latest = max(candidates) if candidates else None
    if latest is None or days is None:
        return None, latest
    cutoff = date.fromisoformat(latest) - timedelta(days=days - 1)
    return cutoff.isoformat(), latest


def _latest_buckets(
    connection: sqlite3.Connection,
    cutoff: str | None,
    *,
    metric: str | None = None,
    table_level: bool = False,
    scope: Collection[ObjectKey] | None = None,
) -> tuple[list[_Row], bool]:
    filters = ["bucket_date IS NOT NULL", "(? IS NULL OR bucket_date >= ?)"]
    params: list[object] = [cutoff, cutoff]
    if scope is not None:
        filters.append(_SCOPE_FILTER)
        params.append(_scope_param(scope))
    if metric is not None:
        filters.append("metric = ?")
        params.append(metric)
    if table_level:
        filters.append("field_name IS NULL AND upstream_object_id IS NULL")
    if _has_axis_since(connection):
        filters.append(_SAME_AXIS_FILTER)
    rows: list[_Row] = connection.execute(
        "SELECT graph_name, object_id, field_name, upstream_object_id, metric, bucket_date, "
        "value, distribution_json, origin, is_estimate FROM observations WHERE id IN ("
        "SELECT MAX(id) FROM observations WHERE " + " AND ".join(filters) + " GROUP BY "
        "graph_name, object_id, field_name, upstream_object_id, metric, bucket_date) "
        "ORDER BY bucket_date DESC, id DESC LIMIT ?",
        (*params, MAX_PULSE_ROWS + 1),
    ).fetchall()
    # Keep the newest buckets when truncating, then plot them in chronological order.
    return rows[:MAX_PULSE_ROWS][::-1], len(rows) > MAX_PULSE_ROWS


def _snapshots(
    connection: sqlite3.Connection,
    cutoff: str | None,
    scope: Collection[ObjectKey] | None = None,
) -> tuple[list[tuple[str, str, str, float, int]], bool]:
    """Table-level row totals per run, bounded by the same window and response cap."""
    filters = [
        "bucket_date IS NULL", "metric = 'rows'", "field_name IS NULL",
        "upstream_object_id IS NULL", "(? IS NULL OR substr(observed_at, 1, 10) >= ?)",
    ]
    params: list[object] = [cutoff, cutoff]
    if scope is not None:
        filters.append(_SCOPE_FILTER)
        params.append(_scope_param(scope))
    rows: list[tuple[str, str, str, float, int]] = connection.execute(
        "SELECT graph_name, object_id, observed_at, value, is_estimate FROM observations "
        "WHERE " + " AND ".join(filters) + " ORDER BY observed_at DESC, id DESC LIMIT ?",
        (*params, MAX_PULSE_ROWS + 1),
    ).fetchall()
    return rows[:MAX_PULSE_ROWS][::-1], len(rows) > MAX_PULSE_ROWS


# Buckets recorded before an object's time axis changed (see ObservationStore) are not plotted.
_SAME_AXIS_FILTER = (
    "NOT EXISTS (SELECT 1 FROM object_state AS s WHERE s.graph_name = observations.graph_name "
    "AND s.object_id = observations.object_id AND s.axis_since_id IS NOT NULL "
    "AND observations.id <= s.axis_since_id)"
)


def _has_axis_since(connection: sqlite3.Connection) -> bool:
    columns = {row[1] for row in connection.execute("PRAGMA table_info(object_state)")}
    return "axis_since_id" in columns


# One JSON array parameter instead of thousands of bound variables; query_only forbids temp tables.
_SCOPE_FILTER = "graph_name || char(31) || object_id IN (SELECT value FROM json_each(?))"


def _scope_param(scope: Collection[ObjectKey]) -> str:
    return json.dumps([f"{graph}\x1f{object_id}" for graph, object_id in scope])


def _signal(signals: LoadedAnomalySignals, key: ObjectKey) -> ObjectAnomalySignal | None:
    signal_file = signals.files.get(key[0])
    return signal_file.objects.get(key[1]) if signal_file is not None else None


def _signal_summary(
    signal: ObjectAnomalySignal | None, signals: LoadedAnomalySignals, key: ObjectKey
) -> dict[str, object]:
    signal_file = signals.files.get(key[0])
    if signal is None or signal_file is None:
        return {"state": None, "delta_7d_pct": None, "expected_range": None,
                "finding_count": 0, "stale": False, "coverage_status": None,
                "coverage_reason": None, "depth": None}
    return {
        "state": signal.state,
        "delta_7d_pct": signal.delta_7d_pct,
        "expected_range": list(signal.expected_range) if signal.expected_range else None,
        "finding_count": len(signal.active_findings),
        "stale": signal_file.stale,
        "coverage_status": signal.coverage_status,
        "coverage_reason": signal.coverage_reason,
        "depth": signal.depth,
    }


def _aggregate_coverage(signals: LoadedAnomalySignals) -> dict[str, object] | None:
    total = observed = degraded = blind = 0
    by_depth: dict[str, int] = {}
    degraded_reasons: dict[str, int] = {}
    blind_reasons: dict[str, int] = {}
    found = False
    for sfile in signals.files.values():
        cov = sfile.coverage
        if not isinstance(cov, dict):
            continue
        found = True
        total += int(cov.get("total") or 0)  # type: ignore[call-overload]
        observed += int(cov.get("observed") or 0)  # type: ignore[call-overload]
        degraded += int(cov.get("degraded") or 0)  # type: ignore[call-overload]
        blind += int(cov.get("blind") or 0)  # type: ignore[call-overload]
        raw_d = cov.get("by_depth")
        if isinstance(raw_d, dict):
            for k, v in raw_d.items():
                by_depth[str(k)] = by_depth.get(str(k), 0) + int(v or 0)
        raw_dr = cov.get("degraded_reasons")
        if isinstance(raw_dr, dict):
            for k, v in raw_dr.items():
                degraded_reasons[str(k)] = degraded_reasons.get(str(k), 0) + int(v or 0)
        raw_br = cov.get("blind_reasons")
        if isinstance(raw_br, dict):
            for k, v in raw_br.items():
                blind_reasons[str(k)] = blind_reasons.get(str(k), 0) + int(v or 0)
    if not found:
        return None
    return {
        "blind": blind,
        "blind_reasons": dict(sorted(blind_reasons.items())),
        "by_depth": dict(sorted(by_depth.items())),
        "degraded": degraded,
        "degraded_reasons": dict(sorted(degraded_reasons.items())),
        "observed": observed,
        "observed_pct": round(100.0 * observed / total, 1) if total else 0.0,
        "total": total,
    }


def _sparkline_points(signals: LoadedAnomalySignals, key: ObjectKey) -> list[list[object]]:
    signal_file = signals.files.get(key[0])
    signal = _signal(signals, key)
    if signal is None or signal_file is None or not signal_file.observed_at:
        return []
    end = date.fromisoformat(signal_file.observed_at[:10])
    count = len(signal.sparkline_14d)
    return [
        [(end - timedelta(days=count - 1 - index)).isoformat(), value]
        for index, value in enumerate(signal.sparkline_14d)
    ]


def _identity(key: ObjectKey, info: Mapping[str, object]) -> dict[str, object]:
    return {
        "graph": key[0],
        "object_id": key[1],
        "id": info.get("id"),
        "label": info.get("label") or key[1],
        "type": info.get("type"),
    }
