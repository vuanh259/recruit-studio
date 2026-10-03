import io
import threading

from src.core.config import settings


class GoogleDriveService:
    def __init__(self):
        self._local = threading.local()

    def _get_service(self):
        if getattr(self._local, "service", None) is None:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            scopes = ["https://www.googleapis.com/auth/drive"]
            credentials = service_account.Credentials.from_service_account_file(settings.GDRIVE_KEY_PATH, scopes=scopes)
            # FastAPI sync handlers execute concurrently; httplib2 clients must
            # not be shared across worker threads.
            self._local.service = build("drive", "v3", credentials=credentials)
        return self._local.service

    def generate_file_id(self) -> str:
        response = self._get_service().files().generateIds(count=1, space="drive", type="files").execute()
        return response["ids"][0]

    def upload_document(self, file_bytes: bytes, file_name: str, mime_type: str, file_id: str) -> str:
        """Upload using a pre-registered ID so crashes can be reconciled."""
        from googleapiclient.http import MediaIoBaseUpload

        media = MediaIoBaseUpload(io.BytesIO(file_bytes), mimetype=mime_type, resumable=True)
        uploaded = (
            self._get_service()
            .files()
            .create(
                body={"id": file_id, "name": file_name, "parents": [settings.GDRIVE_FOLDER_ID]},
                media_body=media,
                fields="id",
            )
            .execute()
        )
        return uploaded["id"]

    def delete_file(self, file_id: str) -> None:
        from googleapiclient.errors import HttpError

        try:
            self._get_service().files().delete(fileId=file_id).execute()
        except HttpError as exc:
            if exc.resp.status != 404:
                raise

    def document_metadata(self, file_id: str) -> dict:
        return self._get_service().files().get(fileId=file_id, fields="id,name,mimeType,size").execute()

    def download_bytes_stream(self, file_id: str) -> io.BytesIO:
        """Download file bytes into a seekable in-memory stream."""
        from googleapiclient.http import MediaIoBaseDownload

        request = self._get_service().files().get_media(fileId=file_id)
        file_stream = io.BytesIO()
        downloader = MediaIoBaseDownload(file_stream, request, chunksize=1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk()
            if file_stream.tell() > 10 * 1024 * 1024:
                raise ValueError("Document exceeds 10 MiB")
        file_stream.seek(0)
        return file_stream

    def export_bytes_stream(self, file_id: str, mime_type: str = "application/pdf") -> io.BytesIO:
        """Export a Google Workspace document (e.g. Google Docs) to PDF or requested MIME."""
        from googleapiclient.http import MediaIoBaseDownload

        request = self._get_service().files().export_media(fileId=file_id, mimeType=mime_type)
        file_stream = io.BytesIO()
        downloader = MediaIoBaseDownload(file_stream, request, chunksize=1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk()
            if file_stream.tell() > 10 * 1024 * 1024:
                raise ValueError("Document exceeds 10 MiB")
        file_stream.seek(0)
        return file_stream

    @property
    def client_email(self) -> str:
        try:
            import json
            with open(settings.GDRIVE_KEY_PATH, "r", encoding="utf-8") as f:
                return json.load(f).get("client_email", "")
        except Exception:
            return ""


drive_service = GoogleDriveService()

