import io

from src.core.config import settings


class GoogleDriveService:
    def __init__(self):
        self.service = None

    def _get_service(self):
        if self.service is None:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            scopes = ["https://www.googleapis.com/auth/drive"]
            credentials = service_account.Credentials.from_service_account_file(
                settings.GDRIVE_KEY_PATH, scopes=scopes
            )
            self.service = build("drive", "v3", credentials=credentials)
        return self.service

    def upload_pdf(self, file_bytes: bytes, file_name: str) -> str:
        """Upload PDF to the configured Google Drive folder and return its ID."""
        from googleapiclient.http import MediaIoBaseUpload

        media = MediaIoBaseUpload(
            io.BytesIO(file_bytes), mimetype="application/pdf", resumable=True
        )
        uploaded = (
            self._get_service()
            .files()
            .create(
                body={"name": file_name, "parents": [settings.GDRIVE_FOLDER_ID]},
                media_body=media,
                fields="id",
            )
            .execute()
        )
        return uploaded["id"]

    def download_bytes_stream(self, file_id: str) -> io.BytesIO:
        """Download file bytes into a seekable in-memory stream."""
        from googleapiclient.http import MediaIoBaseDownload

        request = self._get_service().files().get_media(fileId=file_id)
        file_stream = io.BytesIO()
        downloader = MediaIoBaseDownload(file_stream, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        file_stream.seek(0)
        return file_stream


drive_service = GoogleDriveService()
