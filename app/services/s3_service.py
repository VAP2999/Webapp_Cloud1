import boto3
from botocore.exceptions import ClientError, BotoCoreError
import os
import logging
from typing import Optional
import uuid
import time
from app.services.metrics_service import metrics_service

logger = logging.getLogger(__name__)

class S3Service:
    """
    S3 Service for handling image uploads and deletions.
    Uses IAM role credentials from EC2 instance - no hardcoded credentials.
    Implements lazy initialization - S3 client is only created when needed.
    """
    
    def __init__(self):
        """
        Initialize S3 service configuration.
        Does NOT initialize boto3 client - that happens lazily on first use.
        """
        self.enabled = os.getenv('S3_ENABLED', 'true').lower() == 'true'
        self.bucket_name = os.getenv('S3_BUCKET_NAME', '')
        self._s3_client = None  # Will be initialized lazily
        
        if self.enabled:
            if self.bucket_name:
                logger.info(f"S3 Service configured for bucket: {self.bucket_name}")
            else:
                logger.warning("S3 is enabled but S3_BUCKET_NAME is not set")
        else:
            logger.info("S3 Service disabled (for testing)")
    
    def _get_s3_client(self):
        """
        Lazy initialization of S3 client.
        Only creates the boto3 client when actually needed.
        """
        if not self.enabled:
            raise Exception("S3 is disabled")
        
        if not self.bucket_name:
            raise Exception("S3_BUCKET_NAME is not configured")
        
        # Lazy initialization - create client only on first use
        if self._s3_client is None:
            # boto3 automatically uses IAM role credentials on EC2
            self._s3_client = boto3.client('s3')
            logger.info("S3 client initialized (lazy)")
        
        return self._s3_client
    
    def generate_s3_key(self, user_id: int, product_id: int, filename: str) -> str:
        """
        Generate unique S3 key with UUID to prevent conflicts.
        Format: user_{user_id}/product_{product_id}/{uuid}_{filename}
        """
        if not self.enabled:
            # Return a dummy key for testing
            return f"test/user_{user_id}/product_{product_id}/{filename}"
        
        unique_id = str(uuid.uuid4())
        return f"user_{user_id}/product_{product_id}/{unique_id}_{filename}"
    
    async def upload_image(self, file_content: bytes, s3_key: str, content_type: str) -> dict:
        """
        Upload image to S3 bucket and return metadata.
        Returns metadata dict with ETag and other S3 response data.
        S3 client is initialized here on first call (lazy initialization).
        
        As per Assignment 6: Object metadata must be stored in the database.
        """
        if not self.enabled:
            logger.warning("S3 upload skipped - S3 is disabled")
            # Return dummy metadata for testing
            return {
                'ETag': 'test-etag',
                'ContentLength': len(file_content),
                'ContentType': content_type
            }
        
        # Start timing for metrics
        start_time = time.time()
        
        try:
            # Lazy initialization happens here
            client = self._get_s3_client()
            
            response = client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content,
                ContentType=content_type,
                ServerSideEncryption='AES256'  # Enable server-side encryption
            )
            
            # Record success metrics
            duration_ms = (time.time() - start_time) * 1000
            metrics_service.record_s3_timing("upload", duration_ms)
            
            logger.info(f"Successfully uploaded image to S3 in {duration_ms:.2f}ms: {s3_key}")
            
            # Return metadata from S3 response
            # See AWS docs: https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutObject.html
            return {
                'ETag': response.get('ETag', '').strip('"'),  # Remove quotes from ETag
                'ContentLength': len(file_content),
                'ContentType': content_type,
                'LastModified': response.get('LastModified')
            }
            
        except (ClientError, BotoCoreError) as e:
            # Record error metrics
            duration_ms = (time.time() - start_time) * 1000
            metrics_service.record_s3_timing("upload.error", duration_ms)
            
            logger.error(f"Failed to upload image to S3 after {duration_ms:.2f}ms: {str(e)}", exc_info=True)
            raise Exception(f"Failed to upload image to S3: {str(e)}")
    
    async def delete_image(self, s3_key: str) -> bool:
        """
        Delete image from S3 bucket.
        Returns True if successful, raises exception on failure.
        S3 client is initialized here on first call (lazy initialization).
        """
        if not self.enabled:
            logger.warning("S3 delete skipped - S3 is disabled")
            return True
        
        # Start timing for metrics
        start_time = time.time()
        
        try:
            # Lazy initialization happens here
            client = self._get_s3_client()
            
            client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            # Record success metrics
            duration_ms = (time.time() - start_time) * 1000
            metrics_service.record_s3_timing("delete", duration_ms)
            
            logger.info(f"Successfully deleted image from S3 in {duration_ms:.2f}ms: {s3_key}")
            return True
            
        except (ClientError, BotoCoreError) as e:
            # Record error metrics
            duration_ms = (time.time() - start_time) * 1000
            metrics_service.record_s3_timing("delete.error", duration_ms)
            
            logger.error(f"Failed to delete image from S3 after {duration_ms:.2f}ms: {str(e)}", exc_info=True)
            raise Exception(f"Failed to delete image from S3: {str(e)}")
    
    def get_s3_url(self, s3_key: str) -> str:
        """
        Generate S3 URL for the object.
        Note: This returns the S3 path, not a presigned URL (bucket is private).
        """
        if not self.enabled or not self.bucket_name:
            return f"s3://test-bucket/{s3_key}"
        
        return f"s3://{self.bucket_name}/{s3_key}"

# Singleton instance - but S3 client itself is lazy initialized
s3_service = S3Service()