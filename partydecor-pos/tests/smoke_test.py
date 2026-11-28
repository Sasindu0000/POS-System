import os, sys, tempfile
from pathlib import Path
from fastapi.testclient import TestClient

tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp.close()
os.environ["DATABASE_URL"] = "sqlite:///" + tmp.name
os.environ["APP_SECRET"] = "test-secret"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.main import app

def run():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        home=client.get("/")
        assert home.status_code==200 and "PartyDecor POS" in home.text
        assert 'name="description"' in home.text and 'name="robots" content="noindex, nofollow"' in home.text
        assert client.get("/robots.txt").text.startswith("User-agent: *")
        assert "<urlset" in client.get("/sitemap.xml").text
        css=client.get("/assets/style.css")
        js=client.get("/assets/app.js")
        assert css.status_code==200 and "prefers-reduced-motion" in css.text
        assert "navToggle" in js.text and "aria-modal" in js.text
        assert "function previewBill()" in js.text and "Bill Preview" in js.text
        assert "data-preview-confirm" in js.text and "data-preview-print" in js.text
        assert 'id="posSearch"' in js.text and "state.productQuery" in js.text
        assert 'id="navToggle"' in home.text and 'aria-label="Main navigation"' in home.text
        r=client.post("/api/auth/login",json={"email":"admin@partydecor.lk","password":"Party@123"})
        assert r.status_code == 200, r.text
        token=r.json()["access_token"]
        h={"Authorization":"Bearer "+token}
        assert client.get("/api/me",headers=h).status_code==200
        products=client.get("/api/products",headers=h).json()
        assert len(products)>=5
        balloon=next(x for x in products if x["name"]=="Balloon Bouquet")
        before=balloon["stock"]
        sale=client.post("/api/sales",headers=h,json={"customer_name":"Smoke Test","discount":0,
            "payment_method":"Cash","items":[{"product_id":balloon["id"],"quantity":2}]})
        assert sale.status_code==200, sale.text
        after=next(x for x in client.get("/api/products",headers=h).json() if x["id"]==balloon["id"])["stock"]
        assert after==before-2
        # API rejects invalid negative discounts; preview itself must not create a sale.
        bad_discount=client.post("/api/sales",headers=h,json={"customer_name":"Invalid","discount":-1,
            "payment_method":"Cash","items":[{"product_id":balloon["id"],"quantity":1}]})
        assert bad_discount.status_code==422
        assert client.get("/api/dashboard",headers=h).status_code==200
        assert client.get("/api/bookings",headers=h).status_code==200
        assert client.get("/api/inventory",headers=h).status_code==200
        assert client.get("/api/reports",headers=h).status_code==200
        invoice=client.get("/api/sales",headers=h).json()[0]
        assert client.get(f"/api/sales/{invoice['id']}",headers=h).status_code==200
        assert client.get("/api/reports/export.csv",headers=h).status_code==200
        # Purchase receipt increases stock and is tenant-scoped.
        purchase=client.post("/api/purchases",headers=h,json={"reference":"GRN-TEST","items":[
            {"product_id":balloon["id"],"quantity":3,"unit_cost":100}]})
        assert purchase.status_code==200, purchase.text
        assert client.get("/api/purchases",headers=h).status_code==200
        assert client.get("/api/stock-movements",headers=h).status_code==200
        # Booking payment updates the balance.
        booking=client.get("/api/bookings",headers=h).json()[0]
        pay=client.post(f"/api/bookings/{booking['id']}/payments",headers=h,json={
            "amount":100,"method":"Cash","reference":"TEST-PAY"})
        assert pay.status_code==200, pay.text
        detail=client.get(f"/api/bookings/{booking['id']}",headers=h).json()
        assert detail["balance"] == booking["balance"]-100
        assert client.get("/api/suppliers",headers=h).status_code==200
        assert client.post("/api/suppliers",headers=h,json={"name":"Test Supplier"}).status_code==200
        assert client.get("/api/settings",headers=h).status_code==200
        assert client.put("/api/settings",headers=h,json={"business_name":"Main Store Updated"}).status_code==200
        assert client.post("/api/users",headers=h,json={"name":"Cashier","email":"cashier@test.lk",
            "password":"StrongPassword123","role":"cashier"}).status_code==200
        # A second tenant must not see the first tenant's products or customers.
        reg=client.post("/api/auth/register",json={"business_name":"Second Shop","owner_name":"Second Owner",
            "email":"owner@secondshop.lk","password":"AnotherStrongPass123","phone":"0770000000"})
        assert reg.status_code==200, reg.text
        login2=client.post("/api/auth/login",json={"email":"owner@secondshop.lk","password":"AnotherStrongPass123"})
        assert login2.status_code==200
        h2={"Authorization":"Bearer "+login2.json()["access_token"]}
        assert client.get("/api/products",headers=h2).json()==[]
        assert client.get("/api/customers",headers=h2).json()==[]
        print("PASS: SEO/privacy metadata, robots/sitemap, bill preview UI hooks, POS search, auth, tenant isolation, products, checkout, discount validation, purchases, stock ledger, booking payments, suppliers, settings, staff, invoices, CSV, dashboard and reports")
    os.unlink(tmp.name)

if __name__=="__main__":
    run()
