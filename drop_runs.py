"""Run tracking in public.drop_runs (Postgres).

Tracking is best-effort: a database error is logged and swallowed, so it can
never stop the pipeline or replace the pipeline's own error. If start_run
fails it returns None, and every later call with run_id=None does nothing.
"""
from sqlalchemy import text

from db import get_engine_pg
from logger import logger


def start_run(trigger_type: str) -> str | None:
    """Insert a 'running' row and return its id, or None if tracking failed."""
    try:
        with get_engine_pg().begin() as conn:
            run_id = conn.execute(
                text("INSERT INTO public.drop_runs (trigger_type) VALUES (:trigger_type) RETURNING id"),
                {"trigger_type": trigger_type},
            ).scalar_one()
        return str(run_id)
    except Exception as e:
        logger.warning(f"drop_runs tracking unavailable, continuing without it: {e}")
        return None


def _update(run_id: str | None, sql: str, params: dict, what: str):
    if run_id is None:
        return
    try:
        with get_engine_pg().begin() as conn:
            conn.execute(text(sql), {"id": run_id, **params})
    except Exception as e:
        logger.warning(f"drop_runs {what} failed for run {run_id}: {e}")


def mark_downloaded(run_id: str | None):
    _update(run_id, "UPDATE public.drop_runs SET downloaded_at = now() WHERE id = :id",
            {}, "mark_downloaded")


def set_counts(run_id: str | None, **counts):
    """Set any of records_received / records_processed / records_failed."""
    allowed = {"records_received", "records_processed", "records_failed"}
    unknown = set(counts) - allowed
    if unknown:
        # a coding error, not a database problem: still raise
        raise ValueError(f"Unknown drop_runs columns: {unknown}")
    assignments = ", ".join(f"{col} = :{col}" for col in counts)
    _update(run_id, f"UPDATE public.drop_runs SET {assignments} WHERE id = :id",
            counts, "set_counts")


def finish_run(run_id: str | None, status: str, failure_reason: str = None):
    _update(
        run_id,
        "UPDATE public.drop_runs "
        "SET status = :status, failure_reason = :reason, finished_at = now() "
        "WHERE id = :id",
        {"status": status, "reason": failure_reason},
        "finish_run",
    )
