import os, logging
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
from contextlib import contextmanager
import requests, psycopg2
from flask import Flask, request, jsonify
from PIL import Image, ImageDraw, ImageFont

TOKEN=os.environ["BOT_TOKEN"]; SECRET=os.environ["WEBHOOK_SECRET"]; DB_URL=os.environ["DATABASE_URL"]
TZ=ZoneInfo("Europe/Moscow"); API=f"https://api.telegram.org/bot{TOKEN}"
app=Flask(__name__); logging.basicConfig(level=logging.INFO)
TASKS={
28:("Интересно, что ты сейчас…","расскажи, чем сейчас наполнена твоя жизнь. о чём думаешь, что тебя радует или волнует? представь, что будущий ты ничего не знает о сегодняшнем тебе."),
29:("У меня к тебе большие планы","чего ты хочешь от 2027 года? что мечтаешь попробовать, увидеть, изменить или наконец сделать? можно даже то, что сейчас кажется совершенно нереальным."),
30:("Надеюсь, ты не забыл…","что из сегодняшней жизни тебе особенно хочется сохранить? человека, привычку, интерес, принцип или какое-то чувство?"),
31:("Ну что, как ты там?","оставь сообщение себе, которое ты откроешь 31 декабря 2027 года. задай вопросы, расскажи о чувствах или просто пожелай себе чего-нибудь — независимо от того, каким окажется год.")
}
INTRO="""привет, дорогой друг!

в этом боте мы будем вместе вести отсчёт до нового года и создавать кое-что особенное — письмо самому себе в будущее.

каждый день тебя будет ждать один вопрос. отвечай на него честно, сохраняй свои мысли, мечты и пожелания. из твоих ответов постепенно сложится настоящее письмо себе — тому, кто будет читать его уже через год.

а 31 декабря 2027 года ты сможешь открыть его и узнать, о чём мечтал, что чувствовал и какие слова хотел однажды себе сказать.

ну что, начнём? впереди целый год, и нам есть что сказать себе будущим!"""
OUTRO="""вот и подошёл к концу наш новогодний адвент!

за эти дни мы собрали небольшое письмо себе в будущее — с мечтами, мыслями и пожеланиями, которые однажды будет интересно перечитать.

сохрани его, чтобы 31 декабря 2027 года вернуться к этому моменту и посмотреть, как много изменилось.

с наступающим новым годом, Первый! пусть впереди будет много поводов гордиться собой, смелых мечтаний и счастливых моментов. до встречи в 2027!"""
@contextmanager
def db():
 c=psycopg2.connect(DB_URL)
 try:
  with c.cursor() as q:
   q.execute("CREATE TABLE IF NOT EXISTS users(user_id BIGINT PRIMARY KEY,chat_id BIGINT NOT NULL,first_name TEXT,username TEXT)")
   q.execute("CREATE TABLE IF NOT EXISTS answers(user_id BIGINT,day INT,answer TEXT,PRIMARY KEY(user_id,day))")
   q.execute("CREATE TABLE IF NOT EXISTS pending(user_id BIGINT PRIMARY KEY,day INT NOT NULL)")
   q.execute("CREATE TABLE IF NOT EXISTS sent(day INT PRIMARY KEY)")
  c.commit(); yield c
  c.commit()
 except: c.rollback(); raise
 finally: c.close()
def tg(method,**data):
 r=requests.post(f"{API}/{method}",json=data,timeout=30); r.raise_for_status(); j=r.json()
 if not j.get("ok"): raise RuntimeError(j)
 return j.get("result")
def send(chat,text,markup=None):
 a={"chat_id":chat,"text":text}
 if markup:a["reply_markup"]=markup
 return tg("sendMessage",**a)
def menu():
 return {"inline_keyboard":[[{"text":f"{d} декабря — {TASKS[d][0]}","callback_data":f"answer:{d}"}] for d in TASKS]}
def letter(uid):
 with db() as c:
  with c.cursor() as q:q.execute("SELECT day,answer FROM answers WHERE user_id=%s",(uid,)); answers=dict(q.fetchall())
 im=Image.open("template.jpg").convert("RGBA")
 d=ImageDraw.Draw(im)
 try: font=ImageFont.truetype("DejaVuSans.ttf",13)
 except: font=ImageFont.load_default()
 w,h=im.size
 # Four approved translucent panels, placed as a 2x2 grid over the lower half.
 boxes=[(61,442,396,665),(423,442,758,665),(61,689,396,912),(423,689,758,912)]
 overlay=Image.new("RGBA",im.size,(0,0,0,0)); od=ImageDraw.Draw(overlay)
 for i,b in enumerate(boxes):
  od.rounded_rectangle(b,radius=18,fill=(255,249,251,238),outline=(218,139,166,255),width=2)
  x1,y1,x2,y2=b; od.text((x1+14,y1+10),f"0{i+1}",font=font,fill=(177,94,130,255))
  text=answers.get(28+i,"ответ пока не добавлен") or "ответ пока не добавлен"
  words=text.split(); lines=[]; line=""
  for word in words:
   candidate=(line+" "+word).strip()
   if od.textbbox((0,0),candidate,font=font)[2] < x2-x1-28:line=candidate
   else:
    if line:lines.append(line)
    line=word
  if line:lines.append(line)
  yy=y1+36
  for ln in lines:
   if yy>y2-14:break
   od.text((x1+14,yy),ln,font=font,fill=(75,54,63,255)); yy+=16
 im=Image.alpha_composite(im,overlay).convert("RGB")
 b=BytesIO(); im.save(b,"PNG"); b.seek(0); return b
def photo(chat,bio,caption):
 r=requests.post(f"{API}/sendPhoto",data={"chat_id":chat,"caption":caption},files={"photo":("letter.png",bio,"image/png")},timeout=40); r.raise_for_status()
def process(u):
 if "message" in u:
  m=u["message"]; chat=m["chat"]["id"]; user=m.get("from",{}); uid=user.get("id"); t=m.get("text","").strip()
  if not t:return
  if t.startswith("/start"):
   with db() as c:
    with c.cursor() as q:q.execute("INSERT INTO users VALUES(%s,%s,%s,%s) ON CONFLICT(user_id) DO UPDATE SET chat_id=EXCLUDED.chat_id,first_name=EXCLUDED.first_name,username=EXCLUDED.username",(uid,chat,user.get("first_name",""),user.get("username","")))
   send(chat,INTRO); send(chat,"выбирай задание. новые вопросы приходят каждый день в 13:00 по московскому времени.",menu()); return
  if t=="/answer":send(chat,"выбери вопрос, на который хочешь ответить или который хочешь изменить:",menu());return
  if t=="/letter":photo(chat,letter(uid),"твоё письмо себе в будущее. ответы можно дополнить через /answer.");return
  with db() as c:
   with c.cursor() as q:q.execute("SELECT day FROM pending WHERE user_id=%s",(uid,)); p=q.fetchone()
   if p:
    if len(t)>2500:send(chat,"ответ слишком длинный — сократи его до 2500 символов.");return
    with c.cursor() as q:q.execute("INSERT INTO answers VALUES(%s,%s,%s) ON CONFLICT(user_id,day) DO UPDATE SET answer=EXCLUDED.answer",(uid,p[0],t));q.execute("DELETE FROM pending WHERE user_id=%s",(uid,))
   else:send(chat,"сначала выбери вопрос кнопкой ниже или командой /answer.",menu());return
  send(chat,"ответ сохранён. можешь вернуться к нему позже и отредактировать.")
  if p[0]==31:photo(chat,letter(uid),OUTRO)
  return
 if "callback_query" in u:
  cq=u["callback_query"]; tg("answerCallbackQuery",callback_query_id=cq["id"]); data=cq.get("data","")
  if data.startswith("answer:"):
   day=int(data.split(":")[1]); uid=cq["from"]["id"]; chat=cq["message"]["chat"]["id"]
   if day not in TASKS:return
   now=datetime.now(TZ)
   if now.month==12 and day>now.day:send(chat,"это задание откроется позже.");return
   with db() as c:
    with c.cursor() as q:q.execute("INSERT INTO pending VALUES(%s,%s) ON CONFLICT(user_id) DO UPDATE SET day=EXCLUDED.day",(uid,day));q.execute("SELECT answer FROM answers WHERE user_id=%s AND day=%s",(uid,day));prev=q.fetchone()
   title,prompt=TASKS[day];old="\n\nтвой прошлый ответ:\n"+prev[0] if prev else ""
   send(chat,f"{title}\n\n{prompt}{old}\n\nотправь ответ одним сообщением. его можно будет изменить позже.")
def daily(day):
 title,prompt=TASKS[day]
 with db() as c:
  with c.cursor() as q:
   q.execute("SELECT 1 FROM sent WHERE day=%s",(day,)); already=bool(q.fetchone())
   if already:return {"already_sent":True}
   q.execute("SELECT chat_id FROM users");chats=[r[0] for r in q.fetchall()]
 sent=0
 for chat in chats:
  try:send(chat,f"день {day-27} из 4\n\n{title}\n\n{prompt}\n\nнажми кнопку, чтобы ответить.",{"inline_keyboard":[[{"text":"ответить на вопрос","callback_data":f"answer:{day}"}]]});sent+=1
  except Exception:logging.exception("send failed")
 with db() as c:
  with c.cursor() as q:q.execute("INSERT INTO sent VALUES(%s) ON CONFLICT DO NOTHING",(day,))
 return {"sent":sent}
@app.get("/")
def home():return "advent bot alive"
@app.get("/health")
def health():return jsonify(status="ok",time=datetime.now(TZ).isoformat())
@app.post("/telegram")
def webhook():
 if request.headers.get("X-Telegram-Bot-Api-Secret-Token")!=SECRET:return "forbidden",403
 try:process(request.get_json(force=True))
 except Exception:logging.exception("update failed")
 return "ok"
@app.get("/keepalive")
def keepalive():
 with db() as c:
  with c.cursor() as q:q.execute("SELECT COUNT(*) FROM users");n=q.fetchone()[0]
 return jsonify(status="ok",users=n)
@app.post("/cron/<int:day>")
def cron(day):
 if request.headers.get("X-Cron-Secret")!=SECRET:return "forbidden",403
 if day not in TASKS:return "bad day",400
 return jsonify(daily(day))
if __name__=="__main__":
 port=int(os.getenv("PORT","10000"));app.run(host="0.0.0.0",port=port)
