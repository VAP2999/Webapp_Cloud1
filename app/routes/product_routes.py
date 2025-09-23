from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from typing import List
from app.database.connection import get_db
from app.models.product import Product
from app.models.user import User
from app.schemas import ProductCreate, ProductUpdate, ProductResponse
from app.auth import get_current_user
from datetime import datetime, timezone

router = APIRouter(prefix="/v1/product", tags=["products"])

@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
async def create_product(
    product_data: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new product"""
    
    # Check if SKU already exists
    existing_product = await db.execute(select(Product).where(Product.sku == product_data.sku))
    if existing_product.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product with this SKU already exists"
        )
    
    try:
        db_product = Product(
            name=product_data.name,
            description=product_data.description,
            sku=product_data.sku,
            manufacturer=product_data.manufacturer,
            quantity=product_data.quantity,
            owner_user_id=current_user.id
        )
        
        db.add(db_product)
        await db.commit()
        await db.refresh(db_product)
        
        return db_product
        
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product with this SKU already exists"
        )

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,  # Integer instead of string
    db: AsyncSession = Depends(get_db)  # No authentication required per Swagger
):
    """Get a specific product - public endpoint"""
    
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return product

@router.put("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_product_put(
    product_id: int,  # Integer instead of string
    product_update: ProductCreate,  # PUT requires all fields
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a product (PUT - full update)"""
    
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check ownership
    if product.owner_user_id!=current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this product"
        )
    
    # Check if new SKU conflicts with existing products (excluding current product)
    if product_update.sku != product.sku:
        existing_product = await db.execute(
            select(Product).where(Product.sku == product_update.sku, Product.id != product_id)
        )
        if existing_product.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product with this SKU already exists"
            )
    
    # Update all fields
    product.name = product_update.name
    product.description = product_update.description
    product.sku = product_update.sku
    product.manufacturer = product_update.manufacturer
    product.quantity = product_update.quantity
    product.date_last_updated = datetime.now(timezone.utc)
    
    await db.commit()
    
    # Return 204 No Content as per Swagger spec

@router.patch("/{product_id}",status_code=status.HTTP_204_NO_CONTENT)
async def update_product_patch(
    product_id: int,  # Integer instead of string
    product_update: ProductUpdate,  # PATCH allows partial updates
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a product (PATCH - partial update)"""
    
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check ownership
    if product.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this product"
        )
    
    # Check if new SKU conflicts with existing products (excluding current product)
    if product_update.sku and product_update.sku != product.sku:
        existing_product = await db.execute(
            select(Product).where(Product.sku == product_update.sku, Product.id != product_id)
        )
        if existing_product.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product with this SKU already exists"
            )
    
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
    
    await db.commit()
    await db.refresh(product)
    
    return product

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,  # Integer instead of string
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a product"""
    
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Check ownership
    if product.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this product"
        )
    
    await db.delete(product)
    await db.commit()