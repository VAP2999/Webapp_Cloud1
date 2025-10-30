from fastapi import APIRouter, Depends, status, Path
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from app.database.connection import get_db
from app.models.product import Product
from app.models.image import Image
from app.models.user import User
from app.schemas.product_schemas import ProductCreate, ProductUpdate, ProductResponse
from app.auth import get_current_user
from app.services.s3_service import s3_service
from app.exceptions import (
    handle_route_exceptions,
    safe_db_execute,
    safe_db_commit,
    check_resource_exists,
    check_resource_ownership,
    check_unique_constraint,
    ConflictError,
    NotFoundError,
    AuthorizationError,
    ValidationError,
    log_exception_with_context
)
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/product", tags=["products"])

@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
@handle_route_exceptions
async def create_product(
    product_data: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new product"""
    
    # Check if SKU already exists
    existing_product = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.sku == product_data.sku)
    )
    await check_unique_constraint(existing_product.scalar_one_or_none(), "SKU", "Product")
    
    # Create new product
    db_product = Product(
        name=product_data.name,
        description=product_data.description,
        sku=product_data.sku,
        manufacturer=product_data.manufacturer,
        quantity=product_data.quantity,
        owner_user_id=current_user.id
    )
    
    db.add(db_product)
    
    try:
        await safe_db_commit(db)
        await db.refresh(db_product)
    except Exception as e:
        # Handle IntegrityError specifically for unique constraint
        if "duplicate key" in str(e).lower() or isinstance(e.__cause__, IntegrityError):
            raise ConflictError("Product with this SKU already exists")
        raise
    
    logger.info(
        f"Product created successfully: {db_product.id}",
        extra={'extra_fields': {
            'event': 'product_created',
            'product_id': db_product.id,
            'user_id': current_user.id
        }}
    )
    
    return db_product

@router.get("/{product_id}", response_model=ProductResponse)
@handle_route_exceptions
async def get_product(
    product_id: int = Path(..., gt=0, description="Product ID must be a positive integer"),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific product - public endpoint"""
    
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    
    return product

@router.put("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def update_product_put(
    product_id: int,
    product_update: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a product (PUT - full update)"""
    
    # Get product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # Check if new SKU conflicts with existing products (excluding current product)
    if product_update.sku != product.sku:
        existing_product = await safe_db_execute(
            db,
            db.execute,
            select(Product).where(Product.sku == product_update.sku, Product.id != product_id)
        )
        await check_unique_constraint(existing_product.scalar_one_or_none(), "SKU", "Product")
    
    # Update all fields
    product.name = product_update.name
    product.description = product_update.description
    product.sku = product_update.sku
    product.manufacturer = product_update.manufacturer
    product.quantity = product_update.quantity
    product.date_last_updated = datetime.now(timezone.utc)
    
    await safe_db_commit(db)
    
    logger.info(
        f"Product updated successfully: {product_id}",
        extra={'extra_fields': {
            'event': 'product_updated',
            'product_id': product_id,
            'user_id': current_user.id
        }}
    )

@router.patch("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def update_product_patch(
    product_id: int,
    product_update: ProductUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a product (PATCH - partial update)"""

    update_fields = [
        product_update.name,
        product_update.description, 
        product_update.sku,
        product_update.manufacturer,
        product_update.quantity
    ]
    
    if all(field is None for field in update_fields):
        raise ValidationError("At least one field must be provided for patch update")
    
    # Get product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # Check if new SKU conflicts with existing products (excluding current product)
    if product_update.sku and product_update.sku != product.sku:
        existing_product = await safe_db_execute(
            db,
            db.execute,
            select(Product).where(Product.sku == product_update.sku, Product.id != product_id)
        )
        await check_unique_constraint(existing_product.scalar_one_or_none(), "SKU", "Product")
    
    # Update only provided fields
    if product_update.name is not None:
        product.name = product_update.name
    if product_update.description is not None:
        product.description = product_update.description
    if product_update.sku is not None:
        product.sku = product_update.sku
    if product_update.manufacturer is not None:
        product.manufacturer = product_update.manufacturer
    if product_update.quantity is not None:
        product.quantity = product_update.quantity
    
    product.date_last_updated = datetime.now(timezone.utc)
    
    await safe_db_commit(db)
    
    logger.info(
        f"Product patched successfully: {product_id}",
        extra={'extra_fields': {
            'event': 'product_patched',
            'product_id': product_id,
            'user_id': current_user.id
        }}
    )

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a product.
    
    As per Assignment 6:
    - When deleting a product, associated images must be deleted from S3
    - Image records are cascade deleted from database
    
    This endpoint handles both scenarios:
    1. Test environment (S3 disabled): Only deletes from database
    2. Production (S3 enabled): Deletes from both S3 and database
    """
    
    logger.info(
        f"Product deletion started: {product_id}",
        extra={'extra_fields': {
            'event': 'product_delete_start',
            'product_id': product_id,
            'user_id': current_user.id
        }}
    )
    
    # Get product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # Get all images for this product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Image).where(Image.product_id == product_id)
    )
    images = result.scalars().all()
    
    # Delete images from S3 (only if S3 is enabled and images exist)
    if images and s3_service.enabled:
        logger.info(
            f"Deleting {len(images)} images from S3 for product {product_id}",
            extra={'extra_fields': {
                'event': 's3_batch_delete_start',
                'product_id': product_id,
                'image_count': len(images)
            }}
        )
        
        for image in images:
            # Extract S3 key from s3_bucket_path
            s3_key = image.s3_bucket_path.replace(f"s3://{s3_service.bucket_name}/", "")
            
            try:
                await s3_service.delete_image(s3_key)
                logger.info(f"Deleted S3 object: {s3_key}")
            except Exception as e:
                # Log error but continue - don't fail the entire deletion
                logger.warning(
                    f"Failed to delete S3 object {s3_key}: {str(e)}",
                    extra={'extra_fields': {
                        'event': 's3_delete_warning',
                        's3_key': s3_key,
                        'error': str(e)
                    }}
                )
    
    elif images and not s3_service.enabled:
        # S3 disabled (test mode) - just log and continue
        logger.info(
            f"S3 disabled - skipping deletion of {len(images)} images for product {product_id}",
            extra={'extra_fields': {
                'event': 's3_disabled',
                'product_id': product_id,
                'image_count': len(images)
            }}
        )
    
    # Delete product from database (cascade will delete image records)
    await safe_db_execute(db, db.delete, product)
    await safe_db_commit(db)
    
    logger.info(
        f"Product deleted successfully: {product_id}",
        extra={'extra_fields': {
            'event': 'product_delete_success',
            'product_id': product_id
        }}
    )