"""Compensate external uploads only after checking the durable DB outcome."""

from src.services.storage_service import storage_service as drive_service


def cleanup_upload(conn, drive_file_id: str) -> bool:
    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT state FROM drive_uploads WHERE drive_file_id = %s FOR UPDATE", (drive_file_id,))
            row = cur.fetchone()
            if row is None or row[0] != "PENDING":
                return False
            cur.execute(
                "SELECT 1 FROM candidate_resumes WHERE drive_file_id = %s "
                "UNION ALL SELECT 1 FROM jds WHERE drive_file_id = %s",
                (drive_file_id, drive_file_id),
            )
            if cur.fetchone():
                cur.execute("UPDATE drive_uploads SET state = 'ATTACHED' WHERE drive_file_id = %s", (drive_file_id,))
                return False
            drive_service.delete_file(drive_file_id)
            cur.execute("UPDATE drive_uploads SET state = 'CLEANED' WHERE drive_file_id = %s", (drive_file_id,))
            return True
