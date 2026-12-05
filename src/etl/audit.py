
from datetime import datetime, timezone

from sqlalchemy import text

from database.connection import engine


def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


def start_execution(pipeline_name):

    query = text("""
        INSERT INTO pipeline_execution_log (
            pipeline_name,
            start_time,
            execution_status
        )
        VALUES (
            :pipeline_name,
            :start_time,
            'Running'
        )
    """)

    with engine.begin() as connection:

        result = connection.execute(
            query,
            {
                "pipeline_name": pipeline_name,
                "start_time": utc_now()
            }
        )

        execution_id = result.lastrowid

    return execution_id


def finish_execution(
    connection,
    execution_id,
    status,
    duration,
    processed=0,
    inserted=0,
    updated=0,
    unchanged=0,
    rejected=0,
    error_message=None
):

    query = text("""
        UPDATE pipeline_execution_log
        SET
            end_time = :end_time,
            execution_status = :status,
            execution_time_seconds = :duration,
            records_processed = :processed,
            records_inserted = :inserted,
            records_updated = :updated,
            records_unchanged = :unchanged,
            records_rejected = :rejected,
            error_message = :error_message
        WHERE execution_id = :execution_id
    """)

    connection.execute(
        query,
        {
            "execution_id": execution_id,
            "end_time": utc_now(),
            "status": status,
            "duration": round(duration, 3),
            "processed": processed,
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
            "rejected": rejected,
            "error_message": error_message
        }
    )
