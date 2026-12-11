from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr

# --- Kullanıcı & Auth Şemaları ---
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    role: Optional[str] = "user"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: Optional[str]
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut

# --- Kategori Şemaları ---
class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CategoryOut(BaseModel):
    id: int
    name: str
    description: Optional[str]

    class Config:
        from_attributes = True

# --- Ürün Şemaları ---
class ProductCreate(BaseModel):
    category_id: int
    name: str
    material: Optional[str] = None
    price: float
    stock_quantity: int = 0
    image_url: Optional[str] = None

class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = None
    material: Optional[str] = None
    price: Optional[float] = None
    stock_quantity: Optional[int] = None
    image_url: Optional[str] = None

class ProductOut(BaseModel):
    id: int
    category_id: int
    name: str
    material: Optional[str]
    price: float
    stock_quantity: int
    image_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

# --- Sipariş Şemaları ---
class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int

class OrderCreate(BaseModel):
    shipping_address: str
    items: list[OrderItemCreate]

class OrderItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True

class OrderOut(BaseModel):
    id: int
    user_id: int
    total_amount: float
    shipping_address: str
    status: str
    created_at: datetime
    items: list[OrderItemOut]

    class Config:
        from_attributes = True