from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from supabase import create_client, Client
import os
from dotenv import load_dotenv
import bcrypt
import jwt
from datetime import datetime, timedelta, date
import json
import re
import requests
import random
from typing import Optional

load_dotenv()

app = FastAPI(title="İKEA-Ozon SaaS API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supabase client
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

JWT_SECRET = os.getenv("JWT_SECRET")

# === HELPER FUNCTIONS ===

def get_usd_rate():
    """Canlı TRY/USD kuru al"""
    try:
        response = requests.get("https://api.exchangerate-api.com/v4/latest/USD", timeout=5)
        data = response.json()
        try_rate = data['rates']['TRY']
        print(f"Canlı kur: 1 USD = {try_rate} TRY")
        return try_rate
    except Exception as e:
        print(f"Kur API hatası: {e}, varsayılan 34 kullanılıyor")
        return 34.0

def get_current_user(authorization: str = None):
    """JWT token'dan kullanıcı bilgilerini al"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization.replace("Bearer ", "")
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return {
            "user_id": payload.get("user_id"),
            "email": payload.get("email"),
            "role": payload.get("role", "user")
        }
    except:
        return None

# === MODELS ===

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class OzonCredentials(BaseModel):
    client_id: str
    api_key: str

class ProfitMargin(BaseModel):
    category_name: str
    profit_margin: float

class TicketCreate(BaseModel):
    subject: str
    description: str
    priority: str

class TicketMessage(BaseModel):
    message: Optional[str] = None
    content: Optional[str] = None

class TicketStatus(BaseModel):
    status: str

# === AUTH ENDPOINTS ===

@app.post("/auth/register")
async def register(user: UserRegister):
    """Kullanıcı kaydı"""
    password_hash = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    
    try:
        result = supabase.table("users").insert({
            "email": user.email,
            "password_hash": password_hash,
            "name": user.name,
            "trial_ends_at": (datetime.now() + timedelta(days=7)).isoformat()
        }).execute()
        
        return {
            "success": True,
            "message": "Kayıt başarılı! 7 günlük ücretsiz deneme başladı.",
            "user_id": result.data[0]["id"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/login")
async def login(user: UserLogin):
    """Kullanıcı girişi"""
    result = supabase.table("users").select("*").eq("email", user.email).execute()
    
    if not result.data:
        raise HTTPException(status_code=401, detail="Email veya şifre hatalı")
    
    db_user = result.data[0]
    
    if not bcrypt.checkpw(user.password.encode(), db_user["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Email veya şifre hatalı")
    
    token = jwt.encode({
        "user_id": db_user["id"],
        "email": db_user["email"],
        "role": db_user.get("role", "user"),
        "exp": datetime.now() + timedelta(days=30)
    }, JWT_SECRET, algorithm="HS256")
    
    return {
        "success": True,
        "token": token,
        "user": {
            "id": db_user["id"],
            "email": db_user["email"],
            "name": db_user["name"],
            "plan": db_user["plan"],
            "role": db_user.get("role", "user")
        }
    }

# === PRODUCT ENDPOINTS ===

@app.get("/products")
async def get_products(
    brand: str = "ikea",
    category: str = "lambalar", 
    profit_margin: float = None,
    authorization: str = Header(None)
):
    """Ürünleri döndür (çok markalı)"""
    current_user = get_current_user(authorization)
    user_id = current_user["user_id"] if current_user else 2
    
    # Marka ve kategori mapping
    brand_category_map = {
        "ikea": {
            "lambalar": "data/ikea/ikea_aydinlatma_20260220_134935.json",
            "kulplar": "data/ikea/ikea_kulplar_STOK_20260220_004806.json",
            "mumlar": "data/ikea/ikea_mumlar_BIRLESIK_20260226.json",
        },
        "penti": {
            # Penti kategorileri buraya eklenecek
        },
        "zara_home": {
            # Zara Home kategorileri buraya eklenecek
        }
    }
    
    # Dosya yolunu bul
    if brand not in brand_category_map:
        return {"success": False, "error": f"Marka bulunamadı: {brand}"}
    
    if category not in brand_category_map[brand]:
        return {"success": False, "error": f"Kategori bulunamadı: {category}"}
    
    file_path = os.path.join(
        "/Users/mahmutdizci/Projects/ikea-ozon-saas",
        brand_category_map[brand][category]
    )
    
    print(f"Marka: {brand}, Kategori: {category}")
    print(f"Dosya: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        if profit_margin is None:
            margin_result = supabase.table("user_profit_margins")\
                .select("profit_margin")\
                .eq("user_id", user_id)\
                .eq("brand", brand)\
                .eq("category_name", category)\
                .execute()
            profit_margin = margin_result.data[0]["profit_margin"] if margin_result.data else 100.0
        
        usd_rate = get_usd_rate()
        
        print(f"Toplam ürün: {len(raw_data)}")
        print(f"Kar oranı: {profit_margin}%")
        print(f"Kur: {usd_rate} TRY/USD")
        
        products = []
        for item in raw_data:
            try:
                price_str = item.get('price', '0₺')
                price_clean = price_str.replace('\n', '').replace(' ', '')
                price_clean = re.sub(r'%\d+indirim', '', price_clean)
                price_clean = price_clean.replace('₺', '').replace('.', '')
                price_clean = price_clean.replace(',', '.')
                price_clean = price_clean.strip()
                
                price_try = float(price_clean) if price_clean else 0
                price_usd = round((price_try / usd_rate) * (1 + profit_margin/100), 2)
                
                products.append({
                    "sku": item.get('sku', ''),
                    "name": item.get('name', 'Unknown'),
                    "price_try": price_try,
                    "price_usd": price_usd,
                    "thumbnail": item.get('images', [''])[0] if item.get('images') else '',
                    "stock": "In Stock",
                    "brand": brand
                })
            except Exception as e:
                continue
        
        print(f"Parse edilen ürün: {len(products)}")
        
        return {
            "success": True,
            "products": products,
            "total": len(products),
            "exchange_rate": usd_rate,
            "brand": brand
        }
        
    except Exception as e:
        print(f"HATA: {e}")
        return {
            "success": False,
            "products": [],
            "total": 0,
            "error": str(e)
        }

@app.post("/api/ozon-credentials")
async def save_ozon_credentials(credentials: OzonCredentials):
    """Ozon API bilgilerini kaydet ve test et"""
    try:
        test_response = requests.post(
            "https://api-seller.ozon.ru/v1/product/list",
            headers={
                "Client-Id": credentials.client_id,
                "Api-Key": credentials.api_key
            },
            json={"limit": 1}
        )
        
        if test_response.status_code == 200:
            return {"success": True, "message": "Bağlantı başarılı!"}
        else:
            return {"success": False, "message": f"API hatası: {test_response.status_code}"}
    except Exception as e:
        return {"success": False, "message": f"Bağlantı hatası: {str(e)}"}

# === PROFIT MARGIN ENDPOINTS ===

@app.get("/api/profit-margins")
async def get_profit_margins(authorization: str = Header(None)):
    """Kullanıcının kar marjlarını getir"""
    current_user = get_current_user(authorization)
    user_id = current_user["user_id"] if current_user else 2
    
    result = supabase.table("user_profit_margins")\
        .select("*")\
        .eq("user_id", user_id)\
        .execute()
    
    return {"success": True, "margins": result.data}

@app.post("/api/profit-margins")
async def save_profit_margins(
    margins: list[ProfitMargin],
    authorization: str = Header(None)
):
    """Kullanıcının kar marjlarını kaydet"""
    current_user = get_current_user(authorization)
    user_id = current_user["user_id"] if current_user else 2
    
    try:
        supabase.table("user_profit_margins").delete().eq("user_id", user_id).execute()
        
        data = [
            {
                "user_id": user_id,
                "category_name": m.category_name,
                "profit_margin": m.profit_margin
            }
            for m in margins
        ]
        
        result = supabase.table("user_profit_margins").insert(data).execute()
        return {"success": True, "message": "Kar marjları kaydedildi"}
    except Exception as e:
        return {"success": False, "message": str(e)}

# === SUPPORT TICKET ENDPOINTS ===

@app.get("/api/tickets")
async def get_tickets(authorization: str = Header(None)):
    """Destek taleplerini listele"""
    current_user = get_current_user(authorization)
    
    if not current_user:
        return {"success": True, "tickets": []}
    
    query = supabase.table("support_tickets").select("*, users(email, name)")
    
    if current_user["role"] != "admin":
        query = query.eq("user_id", current_user["user_id"])
    
    result = query.order("created_at", desc=True).execute()
    return {"success": True, "tickets": result.data}

@app.post("/api/tickets")
async def create_ticket(
    ticket: TicketCreate,
    authorization: str = Header(None)
):
    """Yeni destek talebi oluştur"""
    current_user = get_current_user(authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_id = current_user["user_id"]
    
    # SPAM PREVENTION: Sadece normal kullanıcılar için (admin değilse)
    if current_user["role"] != "admin":
        today_start = datetime.combine(date.today(), datetime.min.time()).isoformat()
        
        today_tickets = supabase.table("support_tickets")\
            .select("id")\
            .eq("user_id", user_id)\
            .gte("created_at", today_start)\
            .execute()
        
        if len(today_tickets.data) >= 5:
            raise HTTPException(
                status_code=429, 
                detail="Günlük ticket limitine ulaştınız (5/5). Lütfen yarın tekrar deneyin."
            )
    
    ticket_number = f"TKT-{random.randint(10000, 99999)}"
    priority_lower = ticket.priority.lower()
    
    result = supabase.table("support_tickets").insert({
        "ticket_number": ticket_number,
        "user_id": user_id,
        "subject": ticket.subject,
        "description": ticket.description,
        "priority": priority_lower,
        "status": "open"
    }).execute()
    
    ticket_id = result.data[0]["id"]
    
    # İlk mesaj (description)
    supabase.table("ticket_messages").insert({
        "ticket_id": ticket_id,
        "sender_id": user_id,
        "sender_type": "user",
        "message": ticket.description
    }).execute()
    
    # SLA OTOMATİK MESAJI
    sla_message = (
        "Merhaba,\n\n"
        f"Destek talebiniz alındı. Ticket numaranız: {ticket_number}\n\n"
        "Sorunuzla ilgilenilecek ve en geç 24 saat içinde size dönüş yapılacaktır.\n\n"
        "Teşekkürler,\n"
        "Destek Ekibi"
    )
    
    supabase.table("ticket_messages").insert({
        "ticket_id": ticket_id,
        "sender_id": 0,
        "sender_type": "system",
        "message": sla_message
    }).execute()
    
    return {"success": True, "ticket": result.data[0]}

@app.get("/api/tickets/{ticket_id}")
async def get_ticket_detail(ticket_id: int):
    """Ticket detayları ve mesajları"""
    ticket = supabase.table("support_tickets")\
        .select("*, users(email, name)")\
        .eq("id", ticket_id)\
        .single()\
        .execute()
    
    messages = supabase.table("ticket_messages")\
        .select("*, users(name, email)")\
        .eq("ticket_id", ticket_id)\
        .order("created_at")\
        .execute()
    
    return {
        "success": True,
        "ticket": ticket.data,
        "messages": messages.data
    }

@app.post("/api/tickets/{ticket_id}/messages")
async def add_ticket_message(
    ticket_id: int,
    msg: TicketMessage,
    authorization: str = Header(None)
):
    """Ticket'a mesaj ekle"""
    current_user = get_current_user(authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    message_text = msg.message or msg.content
    if not message_text:
        raise HTTPException(status_code=400, detail="Message is required")
    
    sender_id = current_user["user_id"]
    sender_type = current_user["role"]
    
    result = supabase.table("ticket_messages").insert({
        "ticket_id": ticket_id,
        "sender_id": sender_id,
        "sender_type": sender_type,
        "message": message_text
    }).execute()
    
    supabase.table("support_tickets")\
        .update({"updated_at": datetime.now().isoformat()})\
        .eq("id", ticket_id)\
        .execute()
    
    return {"success": True, "message": result.data[0]}

@app.put("/api/tickets/{ticket_id}/status")
async def update_ticket_status(ticket_id: int, status_data: TicketStatus):
    """Ticket durumunu güncelle"""
    status_lower = status_data.status.lower().replace(" ", "_")
    
    update_data = {"status": status_lower, "updated_at": datetime.now().isoformat()}
    
    if status_lower == "resolved":
        update_data["resolved_at"] = datetime.now().isoformat()
    
    result = supabase.table("support_tickets")\
        .update(update_data)\
        .eq("id", ticket_id)\
        .execute()
    
    return {"success": True, "ticket": result.data[0]}

# === INTERNAL NOTES ENDPOINTS (ADMIN ONLY) ===

@app.get("/api/tickets/{ticket_id}/internal-notes")
async def get_internal_notes(ticket_id: int, authorization: str = Header(None)):
    """Ticket'ın internal notlarını getir (sadece admin)"""
    current_user = get_current_user(authorization)
    
    if not current_user or current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    
    result = supabase.table("ticket_internal_notes")\
        .select("*, users(name, email)")\
        .eq("ticket_id", ticket_id)\
        .order("created_at")\
        .execute()
    
    return {"success": True, "notes": result.data}

@app.post("/api/tickets/{ticket_id}/internal-notes")
async def add_internal_note(
    ticket_id: int,
    note_data: dict,
    authorization: str = Header(None)
):
    """Internal note ekle (sadece admin)"""
    current_user = get_current_user(authorization)
    
    if not current_user or current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    
    note_text = note_data.get("note")
    if not note_text:
        raise HTTPException(status_code=400, detail="Note is required")
    
    result = supabase.table("ticket_internal_notes").insert({
        "ticket_id": ticket_id,
        "admin_id": current_user["user_id"],
        "note": note_text
    }).execute()
    
    return {"success": True, "note": result.data[0]}

# === ADMIN ENDPOINTS ===

@app.get("/admin/users")
async def get_all_users():
    """Tüm kullanıcıları listele (ADMIN)"""
    result = supabase.table("users")\
        .select("id, email, name, plan, role, created_at")\
        .execute()
    
    return {"success": True, "users": result.data}

@app.get("/admin/stats")
async def get_admin_stats():
    """Admin istatistikleri"""
    users_result = supabase.table("users").select("*").execute()
    
    total_users = len(users_result.data)
    free_users = len([u for u in users_result.data if u.get("plan") == "free"])
    paid_users = total_users - free_users
    
    return {
        "success": True,
        "stats": {
            "total_users": total_users,
            "free_users": free_users,
            "paid_users": paid_users
        }
    }

@app.get("/categories")
async def get_categories(brand: str = "ikea"):
    """Aktif kategorileri listele (marka bazlı)"""
    result = supabase.table("categories")\
        .select("*")\
        .eq("brand", brand)\
        .eq("is_active", True)\
        .execute()
    
    return {"success": True, "categories": result.data, "brand": brand}

# === HEALTH CHECK ===

@app.get("/")
async def root():
    return {
        "status": "online",
        "message": "Multi-Brand SaaS API",
        "version": "2.0.0",
        "supported_brands": ["ikea", "penti", "zara_home"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
