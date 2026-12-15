import os

import pandas as pd
from sqlalchemy import Uuid, text

from db import get_db_connection, get_engine_pg

CHUNK_SIZE = 50_000


def stored_count(run_id: str) -> int:
    """Rows already in public.drop_requests for this run."""
    with get_engine_pg().connect() as pg:
        return pg.execute(
            text("SELECT count(*) FROM public.drop_requests WHERE run_id = CAST(:run_id AS uuid)"),
            {"run_id": run_id},
        ).scalar_one()


def store_requests(run_id: str, files: list[str]) -> int:
    """Copy Id, hashInput and code of each input.DROP_<file> table (MSSQL)
    into public.drop_requests (Postgres), in one transaction. Returns rows stored."""
    total = 0
    db = get_db_connection()
    try:
        with get_engine_pg().begin() as pg:
            for file in files:
                table = f"DROP_{os.path.splitext(file)[0]}"
                query = text(f"SELECT Id, hashInput, code FROM input.{table}")
                for chunk in pd.read_sql(query, db.connection(), chunksize=CHUNK_SIZE):
                    chunk = chunk.rename(columns={"Id": "request_id", "hashInput": "hash_input"})
                    chunk["run_id"] = run_id
                    chunk["file_name"] = file
                    chunk.to_sql("drop_requests", pg, schema="public", if_exists="append",
                                 index=False, method="multi", chunksize=1000,
                                 dtype={"run_id": Uuid(as_uuid=False)})
                    total += len(chunk)
    finally:
        db.close()
    return total
