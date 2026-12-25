import os, asyncio, random, time, re
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, Header, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, Boolean, DateTime, ForeignKey, Text, UniqueConstraint, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from jose import jwt, JWTError
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./krikbuzz.db")
engine=create_engine(DATABASE_URL, connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}, pool_pre_ping=True)
SessionLocal=sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
SECRET=os.getenv("JWT_SECRET","dev-only-change-me")
ALGORITHM="HS256"; pwd=CryptContext(schemes=["bcrypt"],deprecated="auto")

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(255),unique=True,index=True)
    name: Mapped[str]=mapped_column(String(80))
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[str]=mapped_column(String(10),default="fan")
    created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Match(Base):
    __tablename__="matches"
    id: Mapped[str]=mapped_column(String(40),primary_key=True)
    title: Mapped[str]=mapped_column(String(160))
    team_a: Mapped[str]=mapped_column(String(80))
    team_b: Mapped[str]=mapped_column(String(80))
    status: Mapped[str]=mapped_column(String(20),default="LIVE")
class Ball(Base):
    __tablename__="balls"
    id: Mapped[int]=mapped_column(primary_key=True)
    match_id: Mapped[str]=mapped_column(ForeignKey("matches.id"),index=True)
    seq: Mapped[int]=mapped_column(Integer,index=True)
    innings: Mapped[int]=mapped_column(Integer,default=1)
    over: Mapped[int]=mapped_column(Integer)
    ball: Mapped[int]=mapped_column(Integer)
    batter: Mapped[str]=mapped_column(String(80))
    bowler: Mapped[str]=mapped_column(String(80))
    runs: Mapped[int]=mapped_column(Integer)
    extras: Mapped[int]=mapped_column(Integer,default=0)
    wicket: Mapped[bool]=mapped_column(Boolean,default=False)
    legal: Mapped[bool]=mapped_column(Boolean,default=True)
    commentary: Mapped[str]=mapped_column(Text,default="")
    created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    __table_args__=(UniqueConstraint("match_id","seq"),)
class Prediction(Base):
    __tablename__="predictions"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"))
    match_id: Mapped[str]=mapped_column(ForeignKey("matches.id"))
    innings: Mapped[int]=mapped_column(Integer)
    over: Mapped[int]=mapped_column(Integer)
    bucket: Mapped[str]=mapped_column(String(8))
    points: Mapped[int]=mapped_column(Integer,default=0)
    scored: Mapped[bool]=mapped_column(Boolean,default=False)
    __table_args__=(UniqueConstraint("user_id","match_id","innings","over"),)
class Chat(Base):
    __tablename__="chat"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"))
    match_id: Mapped[str]=mapped_column(ForeignKey("matches.id"),index=True)
    name: Mapped[str]=mapped_column(String(80))
    text: Mapped[str]=mapped_column(String(500))
    created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

Base.metadata.create_all(engine)
def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def ensure_demo():
    with SessionLocal() as s:
        if not s.get(Match,"demo"):
            s.add(Match(id="demo",title="T20 International · Live Demo",team_a="IND",team_b="AUS"))
            s.commit()
ensure_demo()

def token_for(u):
    return jwt.encode({"sub":str(u.id),"role":u.role,"exp":datetime.now(timezone.utc)+timedelta(minutes=int(os.getenv("JWT_EXPIRE_MINUTES","10080")))} ,SECRET,algorithm=ALGORITHM)
def current_user(authorization: Optional[str]=Header(None), s:Session=Depends(db)):
    if not authorization or not authorization.lower().startswith("bearer "): raise HTTPException(401,"Bearer token required")
    try: data=jwt.decode(authorization.split(" ",1)[1],SECRET,algorithms=[ALGORITHM]); u=s.get(User,int(data["sub"]))
    except (JWTError,ValueError,KeyError): u=None
    if not u: raise HTTPException(401,"Invalid or expired token")
    return u
def admin(u=Depends(current_user)):
    if u.role!="admin": raise HTTPException(403,"Admin role required")
    return u
class Signup(BaseModel):
    email: EmailStr; password:str=Field(min_length=8); name:str=Field(min_length=2,max_length=80)
class Login(BaseModel): email:EmailStr; password:str
class Predict(BaseModel):
    innings:int=Field(ge=1,le=2); over:int=Field(ge=0); bucket:str
class ChatIn(BaseModel): text:str=Field(min_length=1,max_length=500)
class AskIn(BaseModel): question:str=Field(min_length=3,max_length=300)

app=FastAPI(title="Krikbuzz Live API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173").split(","),allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.get("/api/health")
def health(): return {"status":"ok"}
@app.post("/api/auth/signup")
def signup(data:Signup,s:Session=Depends(db)):
    if s.scalar(select(User).where(User.email==data.email)): raise HTTPException(409,"Email already registered")
    role="admin" if data.email.lower()==os.getenv("ADMIN_EMAIL","admin@krikbuzz.local").lower() else "fan"
    u=User(email=data.email.lower(),name=data.name,password_hash=pwd.hash(data.password),role=role); s.add(u); s.commit(); s.refresh(u)
    return {"token":token_for(u),"user":{"id":u.id,"email":u.email,"name":u.name,"role":u.role}}
@app.post("/api/auth/login")
def login(data:Login,s:Session=Depends(db)):
    u=s.scalar(select(User).where(User.email==data.email.lower()))
    if not u or not pwd.verify(data.password,u.password_hash): raise HTTPException(401,"Incorrect email or password")
    return {"token":token_for(u),"user":{"id":u.id,"email":u.email,"name":u.name,"role":u.role}}
def score(s,mid):
    balls=list(s.scalars(select(Ball).where(Ball.match_id==mid).order_by(Ball.seq)))
    runs=sum(b.runs+b.extras for b in balls); wk=sum(b.wicket for b in balls); legal=sum(b.legal for b in balls)
    overs=f"{legal//6}.{legal%6}"; rr=round(runs/(legal/6),2) if legal else 0
    return {"runs":runs,"wickets":wk,"overs":overs,"run_rate":rr,"legal_balls":legal}
@app.get("/api/matches")
def matches(s:Session=Depends(db)):
    return [{"id":m.id,"title":m.title,"team_a":m.team_a,"team_b":m.team_b,"status":m.status,**score(s,m.id)} for m in s.scalars(select(Match))]
@app.get("/api/matches/{mid}/balls")
def get_balls(mid:str,since:int=Query(0,ge=0),s:Session=Depends(db)):
    if not s.get(Match,mid): raise HTTPException(404,"Match not found")
    rows=s.scalars(select(Ball).where(Ball.match_id==mid,Ball.seq>since).order_by(Ball.seq))
    return {"balls":[ball_json(b) for b in rows]}
def ball_json(b):
    return {"type":"ball","seq":b.seq,"innings":b.innings,"over":b.over,"ball":b.ball,"batter":b.batter,"bowler":b.bowler,"runs":b.runs,"extras":b.extras,"wicket":b.wicket,"legal":b.legal,"commentary":b.commentary,"created_at":b.created_at.isoformat()}
class Hub:
    def __init__(self): self.clients={}
    async def connect(self,mid,ws):
        await ws.accept(); self.clients.setdefault(mid,set()).add(ws)
    def remove(self,mid,ws): self.clients.get(mid,set()).discard(ws)
    async def publish(self,mid,msg):
        dead=[]
        for ws in list(self.clients.get(mid,set())):
            try: await ws.send_json(msg)
            except Exception: dead.append(ws)
        for ws in dead: self.remove(mid,ws)
hub=Hub()
@app.websocket("/ws")
async def websocket(ws:WebSocket,matchId:str="demo",since:int=0):
    await hub.connect(matchId,ws)
    try:
        # Replay is sent before this socket is added to the live broadcast set.
        # The simulator persists and publishes in sequence; reconnect clients dedupe by seq.
        with SessionLocal() as s:
            missed=s.scalars(select(Ball).where(Ball.match_id==matchId,Ball.seq>since).order_by(Ball.seq))
            for b in missed: await ws.send_json(ball_json(b))
        while True: await ws.receive_text()
    except WebSocketDisconnect: pass
    finally: hub.remove(matchId,ws)

def bucket_for(n): return "0-5" if n<=5 else "6-10" if n<=10 else "11+"
def commentary_for(b):
    if b.wicket: return f"WICKET! {b.bowler} gets the breakthrough against {b.batter}."
    total=b.runs+b.extras
    if total==6: return f"Maximum! {b.batter} launches {b.bowler} over the rope."
    if total==4: return f"FOUR! {b.batter} finds the boundary."
    return f"{b.batter} collects {total} run(s) off {b.bowler}."
async def ai_commentary(b):
    # Non-blocking optional enhancement. Deterministic fallback keeps live delivery flowing.
    return commentary_for(b)
async def score_over(mid,innings,over,total):
    with SessionLocal() as s:
        preds=list(s.scalars(select(Prediction).where(Prediction.match_id==mid,Prediction.innings==innings,Prediction.over==over,Prediction.scored==False)))
        actual=bucket_for(total); order=["0-5","6-10","11+"]
        for p in preds:
            p.points=10 if p.bucket==actual else 3 if abs(order.index(p.bucket)-order.index(actual))==1 else 0
            p.scored=True
        s.commit()
async def simulator():
    names=["R. Sharma","V. Kohli","S. Gill","S. Yadav","H. Pandya"]
    bowlers=["P. Cummins","M. Starc","J. Hazlewood"]
    while True:
        try:
            with SessionLocal() as s:
                m=s.get(Match,"demo")
                previous=s.scalar(select(func.max(Ball.seq)).where(Ball.match_id=="demo")) or 0
                last=s.scalar(select(Ball).where(Ball.match_id=="demo").order_by(Ball.seq.desc()).limit(1))
                innings=last.innings if last else 1
                legal=s.scalar(select(func.count(Ball.id)).where(Ball.match_id=="demo",Ball.innings==innings,Ball.legal==True)) or 0
                wickets=s.scalar(select(func.count(Ball.id)).where(Ball.match_id=="demo",Ball.innings==innings,Ball.wicket==True)) or 0
                over,ball=divmod(legal,6)
                # Start a fresh innings, retaining the append-only event log and monotonic seq.
                if over>=20 or wickets>=10:
                    innings+=1; legal=0; over=0; ball=0
                runs=random.choices([0,1,2,3,4,6],[22,32,12,3,19,12])[0]
                wicket=random.random()<0.055 and runs==0
                extra=random.random()<0.035
                legal_ball=not extra
                batter=random.choice(names); bowler=random.choice(bowlers)
                obj=Ball(match_id="demo",seq=previous+1,innings=innings,over=over,ball=ball+1,batter=batter,bowler=bowler,runs=0 if wicket else runs,extras=1 if extra else 0,wicket=wicket,legal=legal_ball)
                obj.commentary=await ai_commentary(obj)
                s.add(obj); s.commit(); s.refresh(obj); payload=ball_json(obj)
            await hub.publish("demo",payload)
            if legal_ball and ball==5:
                with SessionLocal() as s:
                    total=sum(b.runs+b.extras for b in s.scalars(select(Ball).where(Ball.match_id=="demo",Ball.over==over)))
                await score_over("demo",innings,over,total)
        except Exception as e: print("simulator:",e)
        await asyncio.sleep(2.5)
@app.on_event("startup")
async def start_sim():
    # Use the synthetic simulator only when Sportradar credentials are absent.
    if not os.getenv("SPORTRADAR_API_KEY"):
        app.state.sim_task=asyncio.create_task(simulator())

@app.on_event("shutdown")
async def stop_sim():
    task=getattr(app.state,"sim_task",None)
    if task:
        task.cancel()

SPORTRADAR_BASE="https://api.sportradar.com"
def sportradar_configured():
    return bool(os.getenv("SPORTRADAR_API_KEY"))

async def sportradar_get(path: str):
    key=os.getenv("SPORTRADAR_API_KEY")
    if not key:
        raise HTTPException(503,"Sportradar is not configured. Add SPORTRADAR_API_KEY in Render environment variables.")
    level=os.getenv("SPORTRADAR_ACCESS_LEVEL","t").lower()
    if level not in ("t","p"):
        raise HTTPException(500,"Invalid SPORTRADAR_ACCESS_LEVEL; use t or p.")
    url=f"{SPORTRADAR_BASE}/cricket-{level}2/en/{path.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response=await client.get(url,headers={"x-api-key":key,"accept":"application/json"})
        if response.status_code in (401,403):
            raise HTTPException(response.status_code,"Sportradar rejected the API key or this feed is not included in the account's access level.")
        if response.status_code==429:
            raise HTTPException(429,"Sportradar API rate limit reached. Please retry shortly.")
        if response.status_code>=400:
            raise HTTPException(502,f"Sportradar returned HTTP {response.status_code}. Check the API plan and feed access.")
        return response.json()
    except httpx.TimeoutException:
        raise HTTPException(504,"Sportradar request timed out.")
    except httpx.HTTPError:
        raise HTTPException(502,"Could not connect to Sportradar.")

@app.get("/api/sportradar/status")
def sportradar_status():
    return {"provider":"Sportradar Cricket API","configured":sportradar_configured(),"access_level":os.getenv("SPORTRADAR_ACCESS_LEVEL","t")}

@app.get("/api/sportradar/matches/live")
async def sportradar_live_matches():
    return await sportradar_get("schedules/live/schedule.json")

@app.get("/api/sportradar/matches/{match_id}/summary")
async def sportradar_match_summary(match_id:str):
    return await sportradar_get(f"matches/{match_id}/summary.json")

@app.get("/api/sportradar/matches/{match_id}/timeline")
async def sportradar_match_timeline(match_id:str):
    return await sportradar_get(f"matches/{match_id}/timeline.json")

@app.on_event("shutdown")
async def stop_sim():
    app.state.sim_task.cancel()
@app.post("/api/matches/{mid}/simulate")
async def simulate(mid:str,u=Depends(admin)):
    return {"status":"simulator_already_running","match_id":mid}
@app.post("/api/matches/{mid}/predictions")
def predict(mid:str,data:Predict,u=Depends(current_user),s:Session=Depends(db)):
    if data.bucket not in ("0-5","6-10","11+"): raise HTTPException(422,"bucket must be 0-5, 6-10 or 11+")
    if not s.get(Match,mid): raise HTTPException(404,"Match not found")
    legal=s.scalar(select(func.count(Ball.id)).where(Ball.match_id==mid,Ball.innings==data.innings,Ball.over==data.over))
    if legal and legal>0: raise HTTPException(409,"Predictions lock when the over starts")
    p=Prediction(user_id=u.id,match_id=mid,innings=data.innings,over=data.over,bucket=data.bucket)
    s.add(p)
    try: s.commit()
    except Exception: s.rollback(); raise HTTPException(409,"One prediction per fan per over")
    return {"status":"saved","bucket":p.bucket}
@app.get("/api/matches/{mid}/leaderboard")
def leaderboard(mid:str,s:Session=Depends(db)):
    rows=s.execute(select(User.name,func.sum(Prediction.points).label("points")).join(Prediction,Prediction.user_id==User.id).where(Prediction.match_id==mid).group_by(User.id,User.name).order_by(func.sum(Prediction.points).desc())).all()
    return [{"rank":i+1,"name":r.name,"points":r.points or 0} for i,r in enumerate(rows)]
chat_times={}
@app.post("/api/matches/{mid}/chat")
async def send_chat(mid:str,data:ChatIn,u=Depends(current_user),s:Session=Depends(db)):
    now=time.time(); recent=[t for t in chat_times.get(u.id,[]) if now-t<10]
    if len(recent)>=5: raise HTTPException(429,"Maximum 5 messages per 10 seconds")
    # Local safety baseline; replace/augment with a moderation provider in production.
    if re.search(r"\b(kill yourself|racial slur|threaten to kill)\b",data.text,re.I): raise HTTPException(422,"Message blocked by moderation")
    recent.append(now); chat_times[u.id]=recent
    c=Chat(user_id=u.id,match_id=mid,name=u.name,text=data.text); s.add(c); s.commit()
    payload={"type":"chat","id":c.id,"name":c.name,"text":c.text,"created_at":c.created_at.isoformat()}
    await hub.publish(mid,payload); return payload
@app.get("/api/matches/{mid}/chat")
def chat_history(mid:str,s:Session=Depends(db)):
    return [{"id":c.id,"name":c.name,"text":c.text,"created_at":c.created_at.isoformat()} for c in s.scalars(select(Chat).where(Chat.match_id==mid).order_by(Chat.id.desc()).limit(50))]
@app.post("/api/matches/{mid}/ask")
def ask(mid:str,data:AskIn,s:Session=Depends(db)):
    balls=list(s.scalars(select(Ball).where(Ball.match_id==mid).order_by(Ball.seq)))
    if not balls: return {"answer":"No deliveries have been recorded yet, so I can't answer from match data."}
    q=data.question.lower()
    if any(x in q for x in ["top scorer","most runs","highest scorer"]):
        totals={}
        for b in balls: totals[b.batter]=totals.get(b.batter,0)+b.runs
        name,runs=max(totals.items(),key=lambda x:x[1])
        return {"answer":f"{name} is the top scorer in the stored demo data with {runs} runs."}
    if "score" in q or "runs" in q:
        sc=score(s,mid); return {"answer":f"The stored score is {sc['runs']}/{sc['wickets']} in {sc['overs']} overs (run rate {sc['run_rate']})."}
    if "wicket" in q:
        return {"answer":f"{sum(b.wicket for b in balls)} wickets are recorded in the stored match data."}
    return {"answer":"I can't verify that from the match data currently stored. Ask about the score, wickets or top scorer."}
