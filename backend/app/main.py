import os, hmac, hashlib, secrets, base64
from datetime import datetime, date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, Float, DateTime, Date, ForeignKey, Boolean, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'partydecor.db'}")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass


# Extended business modules (created automatically for fresh installations).
class BookingPayment(Base):
    __tablename__ = "booking_payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), index=True)
    amount: Mapped[float] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(30), default="Cash")
    reference: Mapped[str] = mapped_column(String(100), default="")
    note: Mapped[str] = mapped_column(String(250), default="")
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    phone: Mapped[str] = mapped_column(String(40), default="")
    email: Mapped[str] = mapped_column(String(180), default="")
    address: Mapped[str] = mapped_column(String(250), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Purchase(Base):
    __tablename__ = "purchases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    supplier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    reference: Mapped[str] = mapped_column(String(80), default="")
    total: Mapped[float] = mapped_column(Float, default=0)
    note: Mapped[str] = mapped_column(String(250), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class PurchaseLine(Base):
    __tablename__ = "purchase_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(180))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_cost: Mapped[float] = mapped_column(Float)
    line_total: Mapped[float] = mapped_column(Float)

class StoreSetting(Base):
    __tablename__ = "store_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), unique=True, index=True)
    business_name: Mapped[str] = mapped_column(String(160), default="PartyDecor")
    phone: Mapped[str] = mapped_column(String(40), default="")
    email: Mapped[str] = mapped_column(String(180), default="")
    address: Mapped[str] = mapped_column(String(250), default="")
    currency: Mapped[str] = mapped_column(String(10), default="LKR")
    invoice_footer: Mapped[str] = mapped_column(String(250), default="Thank you for your business!")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    detail: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(30), default="owner")

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80), default="Accessories")
    kind: Mapped[str] = mapped_column(String(30), default="product")
    price: Mapped[float] = mapped_column(Float, default=0)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    min_stock: Mapped[int] = mapped_column(Integer, default=5)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(40), default="")
    email: Mapped[str] = mapped_column(String(180), default="")

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    event_name: Mapped[str] = mapped_column(String(180))
    event_date: Mapped[date] = mapped_column(Date)
    event_time: Mapped[str] = mapped_column(String(30), default="10:00")
    venue: Mapped[str] = mapped_column(String(250), default="")
    package_name: Mapped[str] = mapped_column(String(180), default="")
    total: Mapped[float] = mapped_column(Float, default=0)
    advance: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(30), default="Upcoming")
    notes: Mapped[str] = mapped_column(Text, default="")

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    invoice_number: Mapped[str] = mapped_column(String(40), index=True)
    customer_name: Mapped[str] = mapped_column(String(150), default="Walk-in customer")
    subtotal: Mapped[float] = mapped_column(Float, default=0)
    discount: Mapped[float] = mapped_column(Float, default=0)
    total: Mapped[float] = mapped_column(Float, default=0)
    payment_method: Mapped[str] = mapped_column(String(30), default="Cash")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    items: Mapped[list["SaleItem"]] = relationship(back_populates="sale", cascade="all, delete-orphan")

class SaleItem(Base):
    __tablename__ = "sale_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(180))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float)
    line_total: Mapped[float] = mapped_column(Float)
    sale: Mapped[Sale] = relationship(back_populates="items")

class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180000)
    return base64.b64encode(salt + digest).decode()

def verify_password(password: str, stored: str) -> bool:
    try:
        raw = base64.b64decode(stored.encode())
        salt, expected = raw[:16], raw[16:]
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

APP_ENV = os.getenv("APP_ENV", "development").lower()
SECRET = os.getenv("APP_SECRET", "dev-only-change-this-secret-before-deployment")
if APP_ENV == "production" and (SECRET == "dev-only-change-this-secret-before-deployment" or len(SECRET) < 32):
    raise RuntimeError("Production requires APP_SECRET with at least 32 characters, supplied through Secret Manager.")
def make_token(user: User) -> str:
    import json, time
    payload = base64.urlsafe_b64encode(json.dumps({
        "uid": user.id, "tid": user.tenant_id, "role": user.role,
        "exp": int(time.time()) + 60 * 60 * 12
    }).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + sig

def read_token(token: str):
    import json, time
    try:
        payload, signature = token.split(".", 1)
        expected = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError()
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if data["exp"] < time.time():
            raise ValueError()
        return data
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired session. Please log in again.")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Please log in.")
    data = read_token(authorization[7:])
    user = db.get(User, data["uid"])
    if not user or user.tenant_id != data["tid"]:
        raise HTTPException(status_code=401, detail="Invalid user.")
    tenant = db.get(Tenant, user.tenant_id)
    if not tenant or tenant.status != "active":
        raise HTTPException(status_code=403, detail="Business account is inactive.")
    return user

app = FastAPI(title="PartyDecor POS API", version="1.0.0")
# Netlify hosts the static frontend; the FastAPI API runs on a separate service.
# Set CORS_ORIGINS to comma-separated trusted frontend origins in the backend host.
_cors_origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

class LoginIn(BaseModel):
    email: str
    password: str

class ProductIn(BaseModel):
    name: str
    category: str = "Accessories"
    kind: str = "product"
    price: float = Field(ge=0)
    stock: int = Field(default=0, ge=0)
    min_stock: int = Field(default=5, ge=0)

class CustomerIn(BaseModel):
    name: str
    phone: str = ""
    email: str = ""

class BookingIn(BaseModel):
    customer_id: int
    event_name: str
    event_date: date
    event_time: str = "10:00"
    venue: str = ""
    package_name: str = ""
    total: float = Field(default=0, ge=0)
    advance: float = Field(default=0, ge=0)
    status: str = "Upcoming"
    notes: str = ""

class SaleLine(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)

class SaleIn(BaseModel):
    customer_name: str = "Walk-in customer"
    discount: float = Field(default=0, ge=0)
    payment_method: str = "Cash"
    items: list[SaleLine]



class RegisterTenantIn(BaseModel):
    business_name: str = Field(min_length=2, max_length=150)
    owner_name: str = Field(min_length=2, max_length=120)
    email: str
    password: str = Field(min_length=12, max_length=128)
    phone: str = ""

class BookingPaymentIn(BaseModel):
    amount: float = Field(gt=0)
    method: str = "Cash"
    reference: str = ""
    note: str = ""

class BookingUpdateIn(BaseModel):
    customer_id: int
    event_name: str
    event_date: date
    event_time: str = "10:00"
    venue: str = ""
    package_name: str = ""
    total: float = Field(ge=0)
    status: str = "Upcoming"
    notes: str = ""

class SupplierIn(BaseModel):
    name: str
    phone: str = ""
    email: str = ""
    address: str = ""

class PurchaseLineIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_cost: float = Field(ge=0)

class PurchaseIn(BaseModel):
    supplier_id: Optional[int] = None
    reference: str = ""
    note: str = ""
    items: list[PurchaseLineIn]

class StoreSettingIn(BaseModel):
    business_name: str
    phone: str = ""
    email: str = ""
    address: str = ""
    currency: str = "LKR"
    invoice_footer: str = "Thank you for your business!"

class UserCreateIn(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=12)
    role: str = "cashier"


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo = os.getenv("SEED_DEMO_DATA", "false" if APP_ENV == "production" else "true").lower() == "true"
        if seed_demo and not db.query(Tenant).first():
            tenant = Tenant(name="Main Store")
            db.add(tenant); db.flush()
            db.add(User(tenant_id=tenant.id, name="Store Owner", email="admin@partydecor.lk",
                        password_hash=hash_password("Party@123"), role="owner"))
            db.add(StoreSetting(tenant_id=tenant.id, business_name="Main Store"))
            seed = [
                ("Birthday Basic Package","Decoration Packages","package",25000,0,0),
                ("Premium Birthday Package","Decoration Packages","package",45000,0,0),
                ("Balloon Arch","Balloons","product",7500,12,3),
                ("Balloon Bouquet","Balloons","product",2500,35,8),
                ("Backdrop (Panel)","Backdrops","product",12000,5,5),
                ("LED Number (1-9)","Props","product",3500,2,3),
                ("Cake Table","Accessories","product",5000,7,2),
                ("Ribbon (Roll)","Accessories","product",850,18,10),
                ("Balloon Stand","Props","product",2200,7,3),
            ]
            for row in seed:
                db.add(Product(tenant_id=tenant.id, name=row[0], category=row[1], kind=row[2],
                               price=row[3], stock=row[4], min_stock=row[5]))
            c1 = Customer(tenant_id=tenant.id, name="Kavindu Perera", phone="0771234567")
            c2 = Customer(tenant_id=tenant.id, name="Dinuli Silva", phone="0712345678")
            db.add_all([c1,c2]); db.flush()
            db.add_all([
                Booking(tenant_id=tenant.id, customer_id=c1.id, event_name="Birthday - Kavindu",
                        event_date=date.today()+timedelta(days=1), event_time="10:00", venue="Colombo",
                        package_name="Premium Birthday Package", total=45000, advance=15000, status="Upcoming"),
                Booking(tenant_id=tenant.id, customer_id=c2.id, event_name="Birthday - Dinuli",
                        event_date=date.today()+timedelta(days=3), event_time="15:00", venue="Nugegoda",
                        package_name="Birthday Basic Package", total=25000, advance=10000, status="Upcoming")
            ])
            db.commit()
    finally:
        db.close()

@app.get("/api/health")
def health():
    return {"status":"ok","service":"PartyDecor POS API"}

@app.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return {"access_token":make_token(user), "token_type":"bearer",
            "user":{"name":user.name,"email":user.email,"role":user.role},
            "tenant":{"id":user.tenant_id,"name":db.get(Tenant,user.tenant_id).name}}

@app.get("/api/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"name":user.name,"email":user.email,"role":user.role,
            "tenant":db.get(Tenant,user.tenant_id).name}

@app.get("/api/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    tid=user.tenant_id
    today=date.today()
    sales_today=db.query(func.coalesce(func.sum(Sale.total),0)).filter(
        Sale.tenant_id==tid, func.date(Sale.created_at)==today.isoformat()).scalar()
    orders=db.query(Booking).filter(Booking.tenant_id==tid, Booking.event_date==today).count()
    upcoming=db.query(Booking).filter(Booking.tenant_id==tid, Booking.event_date>=today,
                                     Booking.status=="Upcoming").count()
    low=db.query(Product).filter(Product.tenant_id==tid, Product.kind=="product",
                                 Product.stock<=Product.min_stock, Product.active==True).count()
    recent=db.query(Sale).filter(Sale.tenant_id==tid).order_by(Sale.created_at.desc()).limit(7).all()
    events=db.query(Booking,Customer).join(Customer,Booking.customer_id==Customer.id).filter(
        Booking.tenant_id==tid, Booking.event_date>=today).order_by(Booking.event_date).limit(5).all()
    return {"today_sales":float(sales_today or 0),"orders_today":orders,"upcoming_events":upcoming,
            "low_stock":low,"recent_sales":[{"date":x.created_at.strftime("%b %d"),"total":x.total} for x in reversed(recent)],
            "events":[{"name":b.event_name,"customer":c.name,"date":b.event_date.isoformat(),
                       "time":b.event_time,"status":b.status} for b,c in events]}

@app.get("/api/products")
def products(user: User=Depends(current_user), db: Session=Depends(get_db)):
    rows=db.query(Product).filter(Product.tenant_id==user.tenant_id,Product.active==True).order_by(Product.id).all()
    return [dict(id=x.id,name=x.name,category=x.category,kind=x.kind,price=x.price,
                 stock=x.stock,min_stock=x.min_stock) for x in rows]

@app.post("/api/products")
def add_product(p: ProductIn, user: User=Depends(current_user), db: Session=Depends(get_db)):
    x=Product(tenant_id=user.tenant_id,**p.model_dump())
    db.add(x); db.commit(); db.refresh(x)
    return {"id":x.id,"message":"Product created"}

@app.get("/api/customers")
def customers(user: User=Depends(current_user), db: Session=Depends(get_db)):
    return [{"id":x.id,"name":x.name,"phone":x.phone,"email":x.email}
            for x in db.query(Customer).filter(Customer.tenant_id==user.tenant_id).order_by(Customer.name).all()]

@app.post("/api/customers")
def add_customer(c: CustomerIn, user: User=Depends(current_user), db: Session=Depends(get_db)):
    x=Customer(tenant_id=user.tenant_id,**c.model_dump())
    db.add(x); db.commit(); db.refresh(x)
    return {"id":x.id,"message":"Customer created"}

@app.get("/api/bookings")
def bookings(user: User=Depends(current_user), db: Session=Depends(get_db)):
    rows=db.query(Booking,Customer).join(Customer,Booking.customer_id==Customer.id).filter(
        Booking.tenant_id==user.tenant_id).order_by(Booking.event_date).all()
    result=[]
    for b,c in rows:
        extra=db.query(func.coalesce(func.sum(BookingPayment.amount),0)).filter(
            BookingPayment.booking_id==b.id,BookingPayment.tenant_id==user.tenant_id).scalar()
        paid=b.advance+float(extra or 0)
        result.append({"id":b.id,"event_name":b.event_name,"customer":c.name,"customer_id":c.id,
             "event_date":b.event_date.isoformat(),"event_time":b.event_time,"venue":b.venue,
             "package_name":b.package_name,"total":b.total,"advance":paid,
             "balance":max(0,b.total-paid),"status":b.status})
    return result

@app.post("/api/bookings")
def add_booking(b: BookingIn, user: User=Depends(current_user), db: Session=Depends(get_db)):
    customer=db.query(Customer).filter(Customer.id==b.customer_id,Customer.tenant_id==user.tenant_id).first()
    if not customer: raise HTTPException(status_code=404,detail="Customer not found.")
    if b.advance>b.total: raise HTTPException(status_code=400,detail="Advance cannot exceed total.")
    x=Booking(tenant_id=user.tenant_id,**b.model_dump())
    db.add(x); db.commit(); db.refresh(x)
    return {"id":x.id,"message":"Booking created"}

@app.post("/api/sales")
def create_sale(s: SaleIn, user: User=Depends(current_user), db: Session=Depends(get_db)):
    if not s.items: raise HTTPException(status_code=400,detail="Add at least one item.")
    try:
        subtotal=0
        resolved=[]
        for line in s.items:
            p=db.query(Product).filter(Product.id==line.product_id,Product.tenant_id==user.tenant_id,
                                       Product.active==True).with_for_update().first()
            if not p: raise HTTPException(status_code=404,detail=f"Product {line.product_id} not found.")
            if p.kind=="product" and p.stock<line.quantity:
                raise HTTPException(status_code=400,detail=f"Insufficient stock for {p.name}.")
            line_total=p.price*line.quantity; subtotal+=line_total
            resolved.append((p,line.quantity,line_total))
        if s.discount>subtotal: raise HTTPException(status_code=400,detail="Discount exceeds subtotal.")
        invoice=f"PD-{datetime.utcnow():%y%m%d}-{secrets.token_hex(3).upper()}"
        sale=Sale(tenant_id=user.tenant_id,invoice_number=invoice,customer_name=s.customer_name,
                  subtotal=subtotal,discount=s.discount,total=subtotal-s.discount,payment_method=s.payment_method)
        db.add(sale); db.flush()
        for p,qty,line_total in resolved:
            sale.items.append(SaleItem(product_id=p.id,product_name=p.name,quantity=qty,
                                       unit_price=p.price,line_total=line_total))
            if p.kind=="product":
                p.stock-=qty
                db.add(StockMovement(tenant_id=user.tenant_id,product_id=p.id,quantity=-qty,reason=f"Sale {invoice}"))
        db.commit()
        return {"id":sale.id,"invoice_number":invoice,"subtotal":subtotal,
                "discount":s.discount,"total":subtotal-s.discount,"message":"Sale completed"}
    except Exception:
        db.rollback()
        raise

@app.get("/api/sales")
def sales(user: User=Depends(current_user), db: Session=Depends(get_db)):
    rows=db.query(Sale).filter(Sale.tenant_id==user.tenant_id).order_by(Sale.created_at.desc()).limit(100).all()
    return [{"id":x.id,"invoice_number":x.invoice_number,"customer_name":x.customer_name,
             "total":x.total,"payment_method":x.payment_method,"created_at":x.created_at.isoformat()} for x in rows]

@app.get("/api/inventory")
def inventory(user: User=Depends(current_user), db: Session=Depends(get_db)):
    rows=db.query(Product).filter(Product.tenant_id==user.tenant_id,Product.kind=="product").all()
    return [{"id":x.id,"name":x.name,"stock":x.stock,"min_stock":x.min_stock,
             "price":x.price,"status":"Low Stock" if x.stock<=x.min_stock else "In Stock"} for x in rows]

@app.post("/api/inventory/{product_id}/adjust")
def adjust_stock(product_id:int, quantity:int, reason:str="Manual stock adjustment",
                 user: User=Depends(current_user), db: Session=Depends(get_db)):
    p=db.query(Product).filter(Product.id==product_id,Product.tenant_id==user.tenant_id,
                               Product.kind=="product").first()
    if not p: raise HTTPException(status_code=404,detail="Product not found.")
    if p.stock+quantity<0: raise HTTPException(status_code=400,detail="Stock cannot become negative.")
    p.stock+=quantity
    db.add(StockMovement(tenant_id=user.tenant_id,product_id=p.id,quantity=quantity,reason=reason))
    db.commit()
    return {"message":"Stock updated","stock":p.stock}

@app.get("/api/reports")
def reports(user: User=Depends(current_user), db: Session=Depends(get_db)):
    tid=user.tenant_id
    total=db.query(func.coalesce(func.sum(Sale.total),0)).filter(Sale.tenant_id==tid).scalar()
    count=db.query(Sale).filter(Sale.tenant_id==tid).count()
    bookings_count=db.query(Booking).filter(Booking.tenant_id==tid).count()
    active_bookings=db.query(Booking).filter(Booking.tenant_id==tid,Booking.status!="Cancelled").all()
    outstanding=0.0
    for booking in active_bookings:
        extra=db.query(func.coalesce(func.sum(BookingPayment.amount),0)).filter(
            BookingPayment.booking_id==booking.id,BookingPayment.tenant_id==tid).scalar()
        outstanding += max(0,booking.total-booking.advance-float(extra or 0))
    return {"total_sales":float(total or 0),"sales_count":count,
            "bookings_count":bookings_count,"outstanding_balance":float(outstanding)}



def audit(db: Session, user: User, action: str, entity: str, entity_id=None, detail=""):
    db.add(AuditLog(tenant_id=user.tenant_id, user_id=user.id, action=action,
                    entity=entity, entity_id=entity_id, detail=detail[:500]))

@app.post("/api/auth/register")
def register_tenant(payload: RegisterTenantIn, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(status_code=409, detail="This email is already registered.")
    tenant = Tenant(name=payload.business_name.strip(), status="active")
    db.add(tenant); db.flush()
    owner = User(tenant_id=tenant.id, name=payload.owner_name.strip(), email=email,
                 password_hash=hash_password(payload.password), role="owner")
    db.add(owner)
    db.add(StoreSetting(tenant_id=tenant.id, business_name=payload.business_name.strip(),
                        phone=payload.phone))
    db.commit()
    return {"message":"Business account created. You can now sign in.", "tenant_id":tenant.id}

@app.get("/api/settings")
def get_settings(user: User=Depends(current_user), db: Session=Depends(get_db)):
    row=db.query(StoreSetting).filter(StoreSetting.tenant_id==user.tenant_id).first()
    if not row:
        tenant=db.get(Tenant,user.tenant_id)
        row=StoreSetting(tenant_id=user.tenant_id,business_name=tenant.name)
        db.add(row); db.commit(); db.refresh(row)
    return {k:getattr(row,k) for k in ("business_name","phone","email","address","currency","invoice_footer")}

@app.put("/api/settings")
def update_settings(payload: StoreSettingIn, user: User=Depends(current_user), db: Session=Depends(get_db)):
    if user.role not in ("owner","manager"):
        raise HTTPException(status_code=403,detail="Only an owner or manager can update store settings.")
    row=db.query(StoreSetting).filter(StoreSetting.tenant_id==user.tenant_id).first()
    if not row:
        row=StoreSetting(tenant_id=user.tenant_id); db.add(row)
    for k,v in payload.model_dump().items(): setattr(row,k,v)
    db.get(Tenant,user.tenant_id).name=payload.business_name
    audit(db,user,"UPDATE","settings",row.id,payload.business_name)
    db.commit()
    return {"message":"Store settings updated."}

@app.put("/api/products/{product_id}")
def update_product(product_id:int, payload:ProductIn, user:User=Depends(current_user), db:Session=Depends(get_db)):
    row=db.query(Product).filter(Product.id==product_id,Product.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Product not found.")
    for k,v in payload.model_dump().items():
        if k=="stock":
            delta=v-row.stock
            if delta: db.add(StockMovement(tenant_id=user.tenant_id,product_id=row.id,quantity=delta,reason="Product edit opening stock"))
        setattr(row,k,v)
    audit(db,user,"UPDATE","product",row.id,row.name)
    db.commit()
    return {"message":"Product updated."}

@app.delete("/api/products/{product_id}")
def archive_product(product_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Product).filter(Product.id==product_id,Product.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Product not found.")
    row.active=False
    audit(db,user,"ARCHIVE","product",row.id,row.name)
    db.commit()
    return {"message":"Product archived."}

@app.put("/api/customers/{customer_id}")
def update_customer(customer_id:int,payload:CustomerIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Customer).filter(Customer.id==customer_id,Customer.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Customer not found.")
    for k,v in payload.model_dump().items(): setattr(row,k,v)
    audit(db,user,"UPDATE","customer",row.id,row.name); db.commit()
    return {"message":"Customer updated."}

@app.get("/api/bookings/{booking_id}")
def booking_detail(booking_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Booking,Customer).join(Customer,Booking.customer_id==Customer.id).filter(
        Booking.id==booking_id,Booking.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Booking not found.")
    b,c=row
    payments=db.query(BookingPayment).filter(BookingPayment.booking_id==b.id,BookingPayment.tenant_id==user.tenant_id).order_by(BookingPayment.paid_at).all()
    paid=b.advance+sum(x.amount for x in payments)
    return {"id":b.id,"event_name":b.event_name,"customer":c.name,"customer_id":c.id,
            "event_date":b.event_date.isoformat(),"event_time":b.event_time,"venue":b.venue,
            "package_name":b.package_name,"total":b.total,"advance":paid,"balance":max(0,b.total-paid),
            "status":b.status,"notes":b.notes,
            "payments":[{"id":x.id,"amount":x.amount,"method":x.method,"reference":x.reference,
                         "note":x.note,"paid_at":x.paid_at.isoformat()} for x in payments]}

@app.put("/api/bookings/{booking_id}")
def update_booking(booking_id:int,payload:BookingUpdateIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Booking).filter(Booking.id==booking_id,Booking.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Booking not found.")
    cust=db.query(Customer).filter(Customer.id==payload.customer_id,Customer.tenant_id==user.tenant_id).first()
    if not cust: raise HTTPException(status_code=404,detail="Customer not found.")
    paid=db.query(func.coalesce(func.sum(BookingPayment.amount),0)).filter(BookingPayment.booking_id==row.id).scalar()
    paid=float(paid or 0)+row.advance
    if payload.total < paid: raise HTTPException(status_code=400,detail="Total cannot be lower than payments already received.")
    for k,v in payload.model_dump().items(): setattr(row,k,v)
    audit(db,user,"UPDATE","booking",row.id,row.event_name); db.commit()
    return {"message":"Booking updated."}

@app.post("/api/bookings/{booking_id}/payments")
def add_booking_payment(booking_id:int,payload:BookingPaymentIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Booking).filter(Booking.id==booking_id,Booking.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Booking not found.")
    paid=db.query(func.coalesce(func.sum(BookingPayment.amount),0)).filter(
        BookingPayment.booking_id==row.id,BookingPayment.tenant_id==user.tenant_id).scalar()
    paid=float(paid or 0)+row.advance
    if paid+payload.amount>row.total:
        raise HTTPException(status_code=400,detail="Payment exceeds the remaining balance.")
    payment=BookingPayment(tenant_id=user.tenant_id,booking_id=row.id,**payload.model_dump())
    db.add(payment); audit(db,user,"PAYMENT","booking",row.id,f"{payload.amount} {payload.method}")
    db.commit()
    return {"message":"Booking payment recorded.","remaining_balance":row.total-paid-payload.amount}

@app.get("/api/suppliers")
def list_suppliers(user:User=Depends(current_user),db:Session=Depends(get_db)):
    rows=db.query(Supplier).filter(Supplier.tenant_id==user.tenant_id,Supplier.active==True).order_by(Supplier.name).all()
    return [{"id":x.id,"name":x.name,"phone":x.phone,"email":x.email,"address":x.address} for x in rows]

@app.post("/api/suppliers")
def add_supplier(payload:SupplierIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=Supplier(tenant_id=user.tenant_id,**payload.model_dump()); db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"message":"Supplier added."}

@app.post("/api/purchases")
def create_purchase(payload:PurchaseIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    if not payload.items: raise HTTPException(status_code=400,detail="Add at least one purchase item.")
    if payload.supplier_id and not db.query(Supplier).filter(Supplier.id==payload.supplier_id,Supplier.tenant_id==user.tenant_id).first():
        raise HTTPException(status_code=404,detail="Supplier not found.")
    resolved=[]; total=0
    for line in payload.items:
        product=db.query(Product).filter(Product.id==line.product_id,Product.tenant_id==user.tenant_id,
                                         Product.kind=="product",Product.active==True).first()
        if not product: raise HTTPException(status_code=404,detail=f"Stock item {line.product_id} not found.")
        line_total=line.quantity*line.unit_cost; total+=line_total; resolved.append((product,line,line_total))
    try:
        purchase=Purchase(tenant_id=user.tenant_id,supplier_id=payload.supplier_id,
                          reference=payload.reference,total=total,note=payload.note)
        db.add(purchase); db.flush()
        for product,line,line_total in resolved:
            db.add(PurchaseLine(purchase_id=purchase.id,product_id=product.id,product_name=product.name,
                                quantity=line.quantity,unit_cost=line.unit_cost,line_total=line_total))
            product.stock+=line.quantity
            db.add(StockMovement(tenant_id=user.tenant_id,product_id=product.id,quantity=line.quantity,
                                 reason=f"Purchase {payload.reference or purchase.id}"))
        audit(db,user,"CREATE","purchase",purchase.id,payload.reference)
        db.commit()
        return {"id":purchase.id,"total":total,"message":"Purchase recorded and stock updated."}
    except Exception:
        db.rollback(); raise

@app.get("/api/purchases")
def list_purchases(user:User=Depends(current_user),db:Session=Depends(get_db)):
    rows=db.query(Purchase).filter(Purchase.tenant_id==user.tenant_id).order_by(Purchase.created_at.desc()).limit(200).all()
    return [{"id":x.id,"reference":x.reference,"total":x.total,"created_at":x.created_at.isoformat(),
             "supplier":db.get(Supplier,x.supplier_id).name if x.supplier_id and db.get(Supplier,x.supplier_id) else "—",
             "note":x.note} for x in rows]

@app.get("/api/stock-movements")
def stock_movements(user:User=Depends(current_user),db:Session=Depends(get_db)):
    rows=db.query(StockMovement).filter(StockMovement.tenant_id==user.tenant_id).order_by(StockMovement.created_at.desc()).limit(250).all()
    return [{"id":x.id,"product":db.get(Product,x.product_id).name if db.get(Product,x.product_id) else "Archived item",
             "quantity":x.quantity,"reason":x.reason,"created_at":x.created_at.isoformat()} for x in rows]

@app.get("/api/sales/{sale_id}")
def sale_detail(sale_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.query(Sale).filter(Sale.id==sale_id,Sale.tenant_id==user.tenant_id).first()
    if not row: raise HTTPException(status_code=404,detail="Invoice not found.")
    settings=db.query(StoreSetting).filter(StoreSetting.tenant_id==user.tenant_id).first()
    return {"id":row.id,"invoice_number":row.invoice_number,"customer_name":row.customer_name,
            "subtotal":row.subtotal,"discount":row.discount,"total":row.total,
            "payment_method":row.payment_method,"created_at":row.created_at.isoformat(),
            "store":settings.business_name if settings else db.get(Tenant,user.tenant_id).name,
            "phone":settings.phone if settings else "","address":settings.address if settings else "",
            "footer":settings.invoice_footer if settings else "Thank you for your business!",
            "items":[{"name":x.product_name,"quantity":x.quantity,"unit_price":x.unit_price,"line_total":x.line_total} for x in row.items]}

@app.get("/api/users")
def list_users(user:User=Depends(current_user),db:Session=Depends(get_db)):
    if user.role!="owner": raise HTTPException(status_code=403,detail="Only the owner can manage users.")
    rows=db.query(User).filter(User.tenant_id==user.tenant_id).order_by(User.id).all()
    return [{"id":x.id,"name":x.name,"email":x.email,"role":x.role} for x in rows]

@app.post("/api/users")
def add_user(payload:UserCreateIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    if user.role!="owner": raise HTTPException(status_code=403,detail="Only the owner can manage users.")
    if payload.role not in ("manager","cashier"): raise HTTPException(status_code=400,detail="Role must be manager or cashier.")
    email=payload.email.strip().lower()
    if db.query(User).filter(func.lower(User.email)==email).first(): raise HTTPException(status_code=409,detail="Email already registered.")
    row=User(tenant_id=user.tenant_id,name=payload.name,email=email,password_hash=hash_password(payload.password),role=payload.role)
    db.add(row); audit(db,user,"CREATE","user",None,email); db.commit()
    return {"message":"User created."}

@app.get("/api/audit")
def audit_logs(user:User=Depends(current_user),db:Session=Depends(get_db)):
    if user.role!="owner": raise HTTPException(status_code=403,detail="Only the owner can view audit logs.")
    rows=db.query(AuditLog).filter(AuditLog.tenant_id==user.tenant_id).order_by(AuditLog.created_at.desc()).limit(200).all()
    return [{"action":x.action,"entity":x.entity,"entity_id":x.entity_id,"detail":x.detail,
             "created_at":x.created_at.isoformat()} for x in rows]

@app.get("/api/reports/export.csv")
def export_report(user:User=Depends(current_user),db:Session=Depends(get_db)):
    import csv, io
    from fastapi.responses import StreamingResponse
    rows=db.query(Sale).filter(Sale.tenant_id==user.tenant_id).order_by(Sale.created_at.desc()).all()
    out=io.StringIO(); writer=csv.writer(out)
    writer.writerow(["Invoice","Customer","Date","Payment Method","Subtotal","Discount","Total"])
    for x in rows: writer.writerow([x.invoice_number,x.customer_name,x.created_at.isoformat(),x.payment_method,x.subtotal,x.discount,x.total])
    return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",
        headers={"Content-Disposition":"attachment; filename=partydecor-sales.csv"})


# Serve the single-page POS frontend.
STATIC_DIR = BASE_DIR / "frontend"
if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")
    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

@app.get("/robots.txt", include_in_schema=False)
def robots_txt():
    # This is a private POS application, not a public marketing website.
    # Keep crawlers away from sign-in and tenant workspaces.
    return PlainTextResponse("User-agent: *\nDisallow: /\n", media_type="text/plain")

@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml():
    # Intentionally empty until a public marketing page and production domain exist.
    return Response(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',
        media_type="application/xml"
    )
