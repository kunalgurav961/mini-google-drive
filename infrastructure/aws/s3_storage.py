"""
AWS S3 implementation of the StorageProvider interface.
"""
import boto3
from io import BytesIO
from typing import IO, Optional

from django.conf import settings

from core.storage.provider import StorageProvider
from core.exceptions.storage_exceptions import FileNotFoundException


class S3StorageProvider(StorageProvider):
    """
    AWS S3 implementation of the StorageProvider interface.
    Requires AWS credentials to be configured in settings.
    """

    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.bucket = settings.AWS_STORAGE_BUCKET_NAME

    def upload(self, file_path: str, file_stream: IO, content_type: str) -> str:
        self.s3_client.upload_fileobj(
            file_stream,
            self.bucket,
            file_path,
            ExtraArgs={'ContentType': content_type},
        )
        return file_path

    def delete(self, file_path: str) -> bool:
        self.s3_client.delete_object(Bucket=self.bucket, Key=file_path)
        return True

    def download(self, file_path: str) -> IO:
        try:
            response = self.s3_client.get_object(Bucket=self.bucket, Key=file_path)
            return response['Body']
        except self.s3_client.exceptions.NoSuchKey:
            raise FileNotFoundException(f"File not found in S3: {file_path}")

    def generate_url(self, file_path: str, expires_in: int = 3600) -> str:
        return self.s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': self.bucket, 'Key': file_path},
            ExpiresIn=expires_in,
        )

    def exists(self, file_path: str) -> bool:
        try:
            self.s3_client.head_object(Bucket=self.bucket, Key=file_path)
            return True
        except Exception:
            return False

    def get_size(self, file_path: str) -> Optional[int]:
        try:
            response = self.s3_client.head_object(Bucket=self.bucket, Key=file_path)
            return response.get('ContentLength')
        except Exception:
            return None
