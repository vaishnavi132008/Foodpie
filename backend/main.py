import os, re
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./foodora.db')
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
connect_args = {'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    phone = Column(String(30), default='')
    created_at = Column(DateTime, default=datetime.utcnow)

class Food(Base):
    __tablename__ = 'foods'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    category = Column(String(80), default='')
    price = Column(Float, nullable=False)
    vegetarian = Column(Boolean, default=True)
    restaurant = Column(String(160), default='')
    description = Column(Text, default='')

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True, index=True)
    order_code = Column(String(40), unique=True, index=True)
    customer_name = Column(String(120), nullable=False)
    email = Column(String(200), default='')
    phone = Column(String(30), default='')
    address = Column(Text, nullable=False)
    items_json = Column(Text, nullable=False)
    total = Column(Float, nullable=False)
    payment_method = Column(String(60), default='Cash on Delivery')
    status = Column(String(60), default='Order Placed')
    created_at = Column(DateTime, default=datetime.utcnow)

class Knowledge(Base):
    __tablename__ = 'knowledge'
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String(200), default='Foodora website')

Base.metadata.create_all(bind=engine)
app = FastAPI(title='FOODORA API', version='1.0.0', description='Foodora CRUD, database and RAG chatbot API')
origins = [x.strip() for x in os.getenv('CORS_ORIGINS', '*').split(',')]
app.add_middleware(CORSMiddleware, allow_origins=['*'] if '*' in origins else origins, allow_credentials=False, allow_methods=['*'], allow_headers=['*'])

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class UserIn(BaseModel):
    name: str
    email: str
    phone: Optional[str] = ''
class FoodIn(BaseModel):
    name: str
    category: str = ''
    price: float
    vegetarian: bool = True
    restaurant: str = ''
    description: str = ''
class OrderIn(BaseModel):
    customer_name: str
    email: str = ''
    phone: str = ''
    address: str
    items: list
    total: float
    payment_method: str = 'Cash on Delivery'
class StatusIn(BaseModel): status: str
class KnowledgeIn(BaseModel): title: str; content: str; source: str = 'Foodora website'
class ChatIn(BaseModel): message: str

@app.get('/')
def root(): return {'message':'FOODORA API is running','docs':'/docs','health':'/health'}
@app.get('/health')
def health(): return {'status':'ok','database':'connected'}

# USER CRUD
@app.post('/api/users', status_code=201)
def create_user(data: UserIn, db: Session=Depends(get_db)):
    if db.query(User).filter(User.email == data.email.lower()).first(): raise HTTPException(409, 'Email already registered')
    obj=User(name=data.name, email=data.email.lower(), phone=data.phone or '')
    db.add(obj); db.commit(); db.refresh(obj)
    return {'id':obj.id,'name':obj.name,'email':obj.email,'phone':obj.phone}
@app.get('/api/users')
def list_users(db: Session=Depends(get_db)):
    return [{'id':u.id,'name':u.name,'email':u.email,'phone':u.phone} for u in db.query(User).order_by(User.id.desc()).all()]
@app.get('/api/users/{user_id}')
def get_user(user_id:int, db:Session=Depends(get_db)):
    u=db.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    return {'id':u.id,'name':u.name,'email':u.email,'phone':u.phone}
@app.put('/api/users/{user_id}')
def update_user(user_id:int, data:UserIn, db:Session=Depends(get_db)):
    u=db.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    u.name=data.name; u.email=data.email.lower(); u.phone=data.phone or ''; db.commit(); db.refresh(u)
    return {'id':u.id,'name':u.name,'email':u.email,'phone':u.phone}
@app.delete('/api/users/{user_id}')
def delete_user(user_id:int, db:Session=Depends(get_db)):
    u=db.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    db.delete(u); db.commit(); return {'message':'User deleted'}

# FOOD CRUD
@app.post('/api/foods', status_code=201)
def create_food(data:FoodIn, db:Session=Depends(get_db)):
    f=Food(**data.model_dump()); db.add(f); db.commit(); db.refresh(f); return food_out(f)
def food_out(f): return {'id':f.id,'name':f.name,'category':f.category,'price':f.price,'vegetarian':f.vegetarian,'restaurant':f.restaurant,'description':f.description}
@app.get('/api/foods')
def list_foods(search:Optional[str]=None, db:Session=Depends(get_db)):
    q=db.query(Food)
    if search: q=q.filter(Food.name.ilike(f'%{search}%'))
    rows=q.order_by(Food.id).all()
    if not rows: return []
    return [food_out(f) for f in rows]
@app.get('/api/foods/{food_id}')
def get_food(food_id:int, db:Session=Depends(get_db)):
    f=db.get(Food,food_id)
    if not f: raise HTTPException(404,'Food not found')
    return food_out(f)
@app.put('/api/foods/{food_id}')
def update_food(food_id:int,data:FoodIn,db:Session=Depends(get_db)):
    f=db.get(Food,food_id)
    if not f: raise HTTPException(404,'Food not found')
    for k,v in data.model_dump().items(): setattr(f,k,v)
    db.commit(); db.refresh(f); return food_out(f)
@app.delete('/api/foods/{food_id}')
def delete_food(food_id:int,db:Session=Depends(get_db)):
    f=db.get(Food,food_id)
    if not f: raise HTTPException(404,'Food not found')
    db.delete(f); db.commit(); return {'message':'Food deleted'}

# ORDER CRUD
@app.post('/api/orders',status_code=201)
def create_order(data:OrderIn,db:Session=Depends(get_db)):
    import json, secrets
    o=Order(order_code='FD'+secrets.token_hex(4).upper(),customer_name=data.customer_name,email=data.email,phone=data.phone,address=data.address,items_json=json.dumps(data.items),total=data.total,payment_method=data.payment_method)
    db.add(o); db.commit(); db.refresh(o); return order_out(o)
def order_out(o):
    import json
    return {'id':o.id,'order_code':o.order_code,'customer_name':o.customer_name,'email':o.email,'phone':o.phone,'address':o.address,'items':json.loads(o.items_json),'total':o.total,'payment_method':o.payment_method,'status':o.status,'created_at':o.created_at.isoformat() if o.created_at else None}
@app.get('/api/orders')
def list_orders(db:Session=Depends(get_db)): return [order_out(o) for o in db.query(Order).order_by(Order.id.desc()).all()]
@app.get('/api/orders/{order_id}')
def get_order(order_id:int,db:Session=Depends(get_db)):
    o=db.get(Order,order_id)
    if not o: raise HTTPException(404,'Order not found')
    return order_out(o)
@app.patch('/api/orders/{order_id}/status')
def update_order_status(order_id:int,data:StatusIn,db:Session=Depends(get_db)):
    o=db.get(Order,order_id)
    if not o: raise HTTPException(404,'Order not found')
    o.status=data.status; db.commit(); db.refresh(o); return order_out(o)
@app.delete('/api/orders/{order_id}')
def delete_order(order_id:int,db:Session=Depends(get_db)):
    o=db.get(Order,order_id)
    if not o: raise HTTPException(404,'Order not found')
    db.delete(o); db.commit(); return {'message':'Order deleted'}

# RAG: retrieve relevant Foodora knowledge, then send retrieved context to OpenAI.
DEFAULT_KNOWLEDGE = [
 ('About FOODORA','FOODORA is a food ordering demo website. It lets visitors explore food categories, restaurants, offers, and food details.'),
 ('Food menu','Food categories include Pizza, Burgers, South Indian, North Indian, Chinese, Biriyani, Desserts, Ice Cream, Milkshakes, Fresh Juices, Snacks, and Healthy Food.'),
 ('Restaurants','The sample restaurants are Pizza Paradise, Burger Boulevard, Dosa Express, Spice Kingdom, Wok & Roll, Juice Junction, Sweet Heaven, and Royal Biriyani House.'),
 ('Cart and checkout','Customers can add food to the cart, change quantities, apply FOODORA20 for 20 percent off or MANGO50 for 50 rupees off orders above 200 rupees, and proceed to checkout.'),
 ('Payment','Payment choices shown in this demo are UPI, Card, and Cash on Delivery. Payments are simulated; the demo does not collect real payment details.'),
 ('Delivery','The demo order tracking shows Order Placed, Preparing Food, Ready for Pickup, Out for Delivery, and Delivered. The displayed tracking is simulated.'),
 ('Offers','FOODORA20 gives 20 percent off. MANGO50 gives 50 rupees off when subtotal is at least 200 rupees. Delivery is free above 500 rupees; otherwise the demo delivery charge is 40 rupees.'),
 ('Account','Visitors can use the Login and Register forms. The current frontend prototype stores its demo session in the browser.'),
]
def seed_knowledge(db):
    if db.query(Knowledge).count()==0:
        for title,content in DEFAULT_KNOWLEDGE: db.add(Knowledge(title=title,content=content))
        db.commit()
def tokenize(s): return set(re.findall(r'[a-z0-9]+',s.lower()))
def retrieve_context(question, db, top_k=4):
    seed_knowledge(db); q=tokenize(question)
    docs=db.query(Knowledge).all(); scored=[]
    for d in docs:
        words=tokenize(d.title+' '+d.content)
        score=len(q & words) / max(1,len(q | words))
        if score: scored.append((score,d))
    scored.sort(key=lambda x:x[0],reverse=True)
    return [{'title':d.title,'content':d.content,'score':round(s,3)} for s,d in scored[:top_k]]
@app.post('/api/knowledge',status_code=201)
def add_knowledge(data:KnowledgeIn,db:Session=Depends(get_db)):
    k=Knowledge(**data.model_dump()); db.add(k); db.commit(); db.refresh(k); return {'id':k.id,'title':k.title,'content':k.content,'source':k.source}
@app.get('/api/knowledge')
def list_knowledge(db:Session=Depends(get_db)):
    seed_knowledge(db); return [{'id':k.id,'title':k.title,'content':k.content,'source':k.source} for k in db.query(Knowledge).all()]
@app.delete('/api/knowledge/{knowledge_id}')
def delete_knowledge(knowledge_id:int,db:Session=Depends(get_db)):
    k=db.get(Knowledge,knowledge_id)
    if not k: raise HTTPException(404,'Knowledge item not found')
    db.delete(k); db.commit(); return {'message':'Knowledge item deleted'}
@app.post('/api/chat')
def chat(data: ChatIn, db: Session = Depends(get_db)):
    question = data.message.strip()
    if not question:
        raise HTTPException(400, 'Message cannot be empty')

    context = retrieve_context(question, db)
    api_key = os.getenv('OPENAI_API_KEY')

    if api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            ctx = '\\n'.join(
                f"{item['title']}: {item['content']}" for item in context
            ) or 'No matching FOODORA information was found.'

            prompt = f"""You are FOODORA's friendly website assistant.
Answer the visitor using only the retrieved FOODORA context below.
If the answer is not present, clearly say you do not have that exact information
and suggest contacting FOODORA support. Do not invent prices, policies, live
delivery information, or order data. Keep answers concise.

Retrieved FOODORA context:
{ctx}

Visitor question: {question}"""

            response = client.responses.create(
                model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                input=prompt
            )
            reply = response.output_text
            return {
                'reply': reply or 'Sorry, I could not prepare a reply.',
                'mode': 'openai-rag',
                'sources': [item['title'] for item in context]
            }
        except Exception as exc:
            # Keep the API usable if the OpenAI service is temporarily unavailable.
            print('OpenAI request failed:', repr(exc))

    if context:
        return {
            'reply': 'Here is what I found on FOODORA: ' +
                     ' '.join(item['content'] for item in context[:2]),
            'mode': 'rag-fallback',
            'sources': [item['title'] for item in context]
        }

    return {
        'reply': 'I could not find that in the FOODORA website information. '
                 'Please ask me about the menu, restaurants, offers, cart, '
                 'payment, or order tracking.',
        'mode': 'rag-fallback',
        'sources': []
    }

@app.on_event('startup')
def startup_seed():
    db=SessionLocal()
    try:
        seed_knowledge(db)
        if db.query(Food).count()==0:
            sample=[('Margherita Pizza','Pizza',249,True,'Pizza Paradise'),('Pepperoni Feast','Pizza',329,False,'Pizza Paradise'),('Classic Cheese Burger','Burgers',179,False,'Burger Boulevard'),('Veggie Crunch Burger','Burgers',149,True,'Burger Boulevard'),('Masala Dosa','South Indian',99,True,'Dosa Express'),('Idli Sambar','South Indian',79,True,'Dosa Express'),('Chicken Biriyani','Biriyani',279,False,'Royal Biriyani House'),('Veg Biriyani','Biriyani',219,True,'Royal Biriyani House')]
            for n,c,p,v,r in sample: db.add(Food(name=n,category=c,price=p,vegetarian=v,restaurant=r,description=f'{n} from {r}.'))
            db.commit()
    finally: db.close()
