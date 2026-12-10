-- Postgres: processed rows of each successful run (filled by drop_requests.store_requests).
CREATE TABLE public.drop_requests (
    id          bigserial   PRIMARY KEY,
    run_id      uuid        NOT NULL REFERENCES public.drop_runs (id),
    request_id  text        NOT NULL,              -- Id from the file, e.g. LTxEHMXpV8N1
    hash_input  text        NOT NULL,              -- Base64 SHA-256, 44 chars
    code        smallint    NOT NULL CHECK (code IN (2, 3, 4, 5)),
    file_name   text        NOT NULL,              -- source file, gives the list type
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_drop_requests_run_id ON public.drop_requests (run_id);
