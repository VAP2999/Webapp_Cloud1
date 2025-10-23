from fastapi import APIRouter, Depends, status,Path
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from app.database.connection import get_db
from app.models.product import Product
from app.models.user import User
from app.schemas.product_schemas import ProductCreate, ProductUpdate, ProductResponse
from app.auth import get_current_user
from app.exceptions import (
    handle_route_exceptions,
    safe_db_execute,
    safe_db_commit,
    check_resource_exists,
    check_resource_ownership,
    check_unique_constraint,
    ConflictError,
    NotFoundError,
    AuthorizationError
)
from datetime import datetime, timezone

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
    
    return db_product

@router.get("/{product_id}", response_model=ProductResponse)
@handle_route_exceptions
async def get_product(
    product_id: int= Path(..., gt=0, description="Product ID must be a positive integer"),
    db: AsyncSession = Depends(get_db)  # No authentication required per Swagger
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
    product_update: ProductCreate,  # PUT requires all fields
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

@router.patch("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def update_product_patch(
    product_id: int,
    product_update: ProductUpdate,  # PATCH allows partial updates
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
        from app.exceptions import ValidationError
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

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a product"""
    
    # Get product
    result = await safe_db_execute(
        db,
        db.execute,
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    await check_resource_exists(product, "Product")
    await check_resource_ownership(product.owner_user_id, current_user.id, "product")
    
    # Get all images for this product before deletion
    result = await safe_db_execute(
        db,
        db.execute,
        select(Image).where(Image.product_id == product_id)
    )
    images = result.scalars().all()
    
    # Delete all images from S3
    for image in images:
        s3_key = image.s3_bucket_path.replace(f"s3://{s3_service.bucket_name}/", "")
        try:
            await s3_service.delete_image(s3_key)
        except Exception as e:
            logger.error(f"Failed to delete S3 object {s3_key}: {str(e)}")
            # Continue with other deletions even if one fails
    
    # Delete product (this will cascade delete image records from database)
    await safe_db_execute(db, db.delete, product)
    await safe_db_commit(db)