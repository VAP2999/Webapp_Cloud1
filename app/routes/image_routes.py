from fastapi import APIRouter, Depends, status, Path, UploadFile, File, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database.connection import get_db
from app.models.image import Image
from app.models.product import Product
from app.models.user import User
from app.schemas.image_schemas import ImageResponse
from app.auth import get_current_user
from app.services.s3_service import s3_service
from app.exceptions import (
    handle_route_exceptions,
    safe_db_execute,
    safe_db_commit,
    check_resource_exists,
    check_resource_ownership,
    NotFoundError,
    AuthorizationError,
    ValidationError,
    log_exception_with_context
)
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/product", tags=["images"])

# Allowed content types
ALLOWED_CONTENT_TYPES = {
    'image/jpeg',
    'image/jpg', 
    'image/png',
    'image/gif',
    'image/bmp',
    'image/webp'
}

# Max file size: 5MB
MAX_FILE_SIZE = 5 * 1024 * 1024

@router.post("/{product_id}/image", status_code=status.HTTP_201_CREATED, response_model=ImageResponse)
@handle_route_exceptions
async def upload_image(
    product_id: int = Path(..., gt=0, description="Product ID must be a positive integer"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload an image for a product.
    Only the product owner can upload images.
    
    As per Assignment 6:
    - Each image must be stored in an S3 bucket
    - Object metadata must be stored in the database
    """
    
    logger.info(
        f"Image upload started for product {product_id}",
        extra={'extra_fields': {
            'event': 'image_upload_start',
            'product_id': product_id,
            'user_id': current_user.id,
            'filename': file.filename
        }}
    )
    
    # 1. Verify product exists and user owns it
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # 2. Validate file type
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValidationError(f"Invalid file type. Allowed types: {', '.join(ALLOWED_CONTENT_TYPES)}")
    
    # 3. Read file content and validate size
    file_content = await file.read()
    if len(file_content) > MAX_FILE_SIZE:
        raise ValidationError(f"File size exceeds maximum allowed size of {MAX_FILE_SIZE / 1024 / 1024}MB")
    
    if len(file_content) == 0:
        raise ValidationError("File is empty")
    
    # 4. Generate unique S3 key
    s3_key = s3_service.generate_s3_key(
        user_id=current_user.id,
        product_id=product_id,
        filename=file.filename
    )
    
    # 5. Upload to S3 and get metadata
    try:
        logger.info(
            f"Uploading to S3: {s3_key}",
            extra={'extra_fields': {
                'event': 's3_upload_start',
                's3_key': s3_key,
                'content_type': file.content_type,
                'size': len(file_content)
            }}
        )
        s3_metadata = await s3_service.upload_image(file_content, s3_key, file.content_type)
        logger.info(
            f"S3 upload successful: {s3_key}",
            extra={'extra_fields': {
                'event': 's3_upload_success',
                's3_key': s3_key
            }}
        )
    except Exception as e:
        log_exception_with_context(
            exc=e,
            endpoint="/v1/product/{product_id}/image",
            message=f"S3 upload failed for key: {s3_key}",
            event="s3_upload_failed",
            status_code=400,
            extra_data={
                'product_id': product_id,
                's3_key': s3_key,
                'filename': file.filename
            }
        )
        raise ValidationError("Failed to upload image to storage")
    
    # 6. Save image record with S3 metadata to database
    s3_url = s3_service.get_s3_url(s3_key)
    db_image = Image(
        product_id=product_id,
        file_name=file.filename,
        s3_bucket_path=s3_url,
        content_type=s3_metadata['ContentType'],
        content_length=s3_metadata['ContentLength'],
        etag=s3_metadata.get('ETag'),
        last_modified=s3_metadata.get('LastModified')
    )
    
    db.add(db_image)
    
    try:
        await safe_db_commit(db)
        await db.refresh(db_image)
        logger.info(
            f"Image uploaded successfully: {db_image.image_id}",
            extra={'extra_fields': {
                'event': 'image_upload_success',
                'image_id': db_image.image_id,
                'product_id': product_id
            }}
        )
    except Exception as e:
        # If database save fails, attempt to delete from S3
        try:
            await s3_service.delete_image(s3_key)
            logger.warning(f"Cleaned up S3 object after database error: {s3_key}")
        except Exception as cleanup_error:
            logger.error(
                f"Failed to cleanup S3 object after database error: {s3_key}",
                extra={'extra_fields': {
                    'event': 's3_cleanup_failed',
                    's3_key': s3_key,
                    'error': str(cleanup_error)
                }}
            )
        raise
    
    return db_image

@router.get("/{product_id}/image/{image_id}", response_model=ImageResponse)
@handle_route_exceptions
async def get_image(
    product_id: int = Path(..., gt=0, description="Product ID must be a positive integer"),
    image_id: int = Path(..., gt=0, description="Image ID must be a positive integer"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get image metadata by ID.
    Public endpoint - no authentication required.
    """
    
    # Verify product exists
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    await check_resource_exists(product, "Product")
    
    # Get image
    result = await safe_db_execute(
        db,
        db.execute,
        select(Image).where(Image.image_id == image_id, Image.product_id == product_id)
    )
    image = result.scalar_one_or_none()
    
    await check_resource_exists(image, "Image")
    
    return image

@router.get("/{product_id}/image", response_model=list[ImageResponse])
@handle_route_exceptions
async def get_all_images(
    product_id: int = Path(..., gt=0, description="Product ID must be a positive integer"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all images for a product.
    Public endpoint - no authentication required.
    """
    
    # Verify product exists
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    await check_resource_exists(product, "Product")
    
    # Get all images for this product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Image).where(Image.product_id == product_id)
    )
    images = result.scalars().all()
    
    return images

@router.delete("/{product_id}/image/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def delete_image(
    product_id: int = Path(..., gt=0, description="Product ID must be a positive integer"),
    image_id: int = Path(..., gt=0, description="Image ID must be a positive integer"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an image.
    Only the product owner can delete images.
    """
    
    logger.info(
        f"Image deletion started: product {product_id}, image {image_id}",
        extra={'extra_fields': {
            'event': 'image_delete_start',
            'product_id': product_id,
            'image_id': image_id,
            'user_id': current_user.id
        }}
    )
    
    # 1. Verify product exists and user owns it
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # 2. Get image
    result = await safe_db_execute(
        db,
        db.execute,
        select(Image).where(Image.image_id == image_id, Image.product_id == product_id)
    )
    image = result.scalar_one_or_none()
    
    await check_resource_exists(image, "Image")
    
    # 3. Extract S3 key from s3_bucket_path (format: s3://bucket-name/key)
    s3_key = image.s3_bucket_path.replace(f"s3://{s3_service.bucket_name}/", "")
    
    # 4. Delete from S3 first
    try:
        logger.info(
            f"Deleting from S3: {s3_key}",
            extra={'extra_fields': {
                'event': 's3_delete_start',
                's3_key': s3_key
            }}
        )
        await s3_service.delete_image(s3_key)
        logger.info(
            f"S3 deletion successful: {s3_key}",
            extra={'extra_fields': {
                'event': 's3_delete_success',
                's3_key': s3_key
            }}
        )
    except Exception as e:
        log_exception_with_context(
            exc=e,
            endpoint="/v1/product/{product_id}/image/{image_id}",
            message=f"S3 delete failed for key: {s3_key}",
            event="s3_delete_failed",
            status_code=400,
            extra_data={
                'product_id': product_id,
                'image_id': image_id,
                's3_key': s3_key
            }
        )
        raise ValidationError("Failed to delete image from storage")
    
    # 5. Delete from database
    await safe_db_execute(db, db.delete, image)
    await safe_db_commit(db)
    
    logger.info(
        f"Image deleted successfully: {image_id}",
        extra={'extra_fields': {
            'event': 'image_delete_success',
            'image_id': image_id,
            'product_id': product_id
        }}
    )