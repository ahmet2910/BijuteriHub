from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import get_db
import models, schemas, auth

app = FastAPI(title="BijuteriHub API", version="1.0.0")

# Flutter mobil uygulaması bağlantısı için CORS izni
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"mesaj": "BijuteriHub API aktif!"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"durum": "OK", "veritabani": "PostgreSQL baglantisi basarili"}

# --- AUTH ENDPOINT'LERİ ---
@app.post("/auth/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bu e-posta adresi zaten kayıtlı.")
    
    new_user = models.User(
        full_name=user_in.full_name,
        email=user_in.email,
        password_hash=auth.hash_password(user_in.password),
        phone=user_in.phone,
        role=user_in.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/auth/login", response_model=schemas.Token)
def login(user_in: schemas.UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == user_in.email).first()
    if not user or not auth.verify_password(user_in.password, user.password_hash):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı.")
    
    token = auth.create_access_token(data={"sub": str(user.id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": user}

@app.get("/auth/me", response_model=schemas.UserOut)
def get_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

# --- KATEGORİ ENDPOINT'LERİ ---
@app.post("/categories", response_model=schemas.CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    cat_in: schemas.CategoryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Kategori eklemek için admin yetkisi gerekir.")
    
    existing = db.query(models.Category).filter(models.Category.name == cat_in.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bu kategori zaten mevcut.")
    
    category = models.Category(name=cat_in.name, description=cat_in.description)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category

@app.get("/categories", response_model=List[schemas.CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(models.Category).all()

from typing import Optional

# --- ÜRÜN (PRODUCTS) ENDPOINT'LERİ ---
@app.post("/products", response_model=schemas.ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    prod_in: schemas.ProductCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Ürün eklemek için admin yetkisi gerekir.")
    
    category = db.query(models.Category).filter(models.Category.id == prod_in.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Belirtilen kategori bulunamadı.")
    
    product = models.Product(**prod_in.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@app.get("/products", response_model=List[schemas.ProductOut])
def list_products(
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Product)
    if category_id:
        query = query.filter(models.Product.category_id == category_id)
    if search:
        query = query.filter(models.Product.name.ilike(f"%{search}%"))
    return query.all()

@app.put("/products/{product_id}", response_model=schemas.ProductOut)
def update_product(
    product_id: int,
    prod_in: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Ürün güncellemek için admin yetkisi gerekir.")
    
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı.")
    
    for key, value in prod_in.model_dump(exclude_unset=True).items():
        setattr(product, key, value)
    
    db.commit()
    db.refresh(product)
    return product

@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Ürün silmek için admin yetkisi gerekir.")
    
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Ürün bulunamadı.")
    
    db.delete(product)
    db.commit()

# --- SİPARİŞ (ORDERS) ENDPOINT'LERİ ---
@app.post("/orders", response_model=schemas.OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    order_in: schemas.OrderCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if not order_in.items:
        raise HTTPException(status_code=400, detail="Sipariş sepeti boş olamaz.")
    
    total_amount = 0.0
    order_items_to_create = []

    for item in order_in.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Ürün bulunamadı (ID: {item.product_id})")
        if product.stock_quantity < item.quantity:
            raise HTTPException(status_code=400, detail=f"'{product.name}' için yeterli stok yok (Mevcut: {product.stock_quantity})")
        
        product.stock_quantity -= item.quantity
        line_total = product.price * item.quantity
        total_amount += line_total
        order_items_to_create.append(
            models.OrderItem(product_id=product.id, quantity=item.quantity, unit_price=product.price)
        )

    new_order = models.Order(
        user_id=current_user.id,
        total_amount=total_amount,
        shipping_address=order_in.shipping_address,
        items=order_items_to_create
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    return new_order

@app.get("/orders/my", response_model=List[schemas.OrderOut])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.Order).filter(models.Order.user_id == current_user.id).all()