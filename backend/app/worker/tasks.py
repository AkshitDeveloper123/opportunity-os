import argparse

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.connectors.ingestion import sync_source
from app.worker.celery_app import celery_app


@celery_app.task(name="opportunityos.sync_source", bind=True, max_retries=2)
def sync_source_task(self, source_key: str) -> dict:
    with SessionLocal() as db:
        run = sync_source(db, source_key, trigger_type="scheduled", worker_mode="celery")
        return {
            "run_id": str(run.id),
            "status": run.status,
            "fetched": run.records_fetched,
            "created": run.records_created,
        }


def run_sync_job(source_key: str, trigger_type: str = "manual"):
    settings = get_settings()
    targets = ["hackalendar", "brabble"] if source_key == "all" else [source_key]

    if settings.redis_url:
        try:
            task_ids = []
            for t in targets:
                res = sync_source_task.delay(t)
                task_ids.append(res.id)
            return {"queued": True, "mode": "celery_redis", "task_ids": task_ids}
        except Exception:
            # Fall back transparently to synchronous execution if broker is unreachable
            pass

    runs = []
    with SessionLocal() as db:
        for t in targets:
            run = sync_source(db, t, trigger_type=trigger_type, worker_mode="in_process")
            runs.append(
                {
                    "id": str(run.id),
                    "source_key": t,
                    "status": run.status,
                    "fetched": run.records_fetched,
                    "created": run.records_created,
                    "updated": run.records_updated,
                    "skipped": run.records_skipped,
                    "error_message": run.error_message,
                }
            )
    return {"queued": False, "mode": "in_process_fallback", "runs": runs}


def main():
    parser = argparse.ArgumentParser(description="Run OpportunityOS background ingestion tasks")
    parser.add_argument("command", choices=["sync"])
    parser.add_argument("--source", default="all", choices=["all", "hackalendar", "brabble"])
    args = parser.parse_args()
    if args.command == "sync":
        out = run_sync_job(args.source, trigger_type="cli")
        print(out)


if __name__ == "__main__":
    main()
