import os, json, logging, textwrap
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
import requests
import psycopg2
from flask import Flask, request, jsonify
from PIL import Image, ImageDraw, ImageFont

TOKEN=os.environ["BOT_TOKEN"]
WEBHOOK_SECRET=os.environ["WEBHOOK_SECRET"]
DATABASE_URL=os.environ["DATABASE_URL"]
ADMIN_IDS={int(x) for x in os.getenv("ADMIN_IDS","").split(",") if x.strip()}
TZ=ZoneInfo("Europe/Moscow")
BASE="https://api.telegram.org/bot"+TOKEN
app=Flask(__name__)
TASKS={
28:("Интересно, что ты сейчас…","расскажи, чем сейчас наполнена твоя жизнь. о чём думаешь, что тебя радует или волнует? представь, что будущий ты ничего не знает о сегодняшнем тебе."),
29:("У меня к тебе большие планы","чего ты хочешь от 2027 года? что мечтаешь попробовать, увидеть, изменить или наконец сделать? можно даже то, что сейчас кажется совершенно нереальным."),
30:("Надеюсь, ты не забыл…","что из сегодняшней жизни тебе особенно хочется сохранить? человека, привычку, интерес, принцип или какое-то чувство?"),
31:("Ну что, как ты там?","оставь сообщение себе, которое ты откроешь 31 декабря 2027 года. задай вопросы, расскажи о чувствах или просто пожелай себе чего-нибудь — независимо от того, каким окажется год.")
}
INTRO=("привет, дорогой друг!\n\nв этом боте мы будем вместе вести отсчёт до нового года и создавать кое-что особенное — письмо самому себе в будущее.\n\nкаждый день тебя будет ждать один вопрос. отвечай на него честно, сохраняй свои мысли, мечты и пожелания. из твоих ответов постепенно сложится настоящее письмо себе — тому, кто будет читать его уже через год.\n\nа 31 декабря 2027 года ты сможешь открыть его и узнать, о чём мечтал, что чувствовал и какие слова хотел однажды себе сказать.\n\nну что, начнём? впереди целый год, и нам есть что сказать себе будущим!")
OUTRO=("вот и подошёл к концу наш новогодний адвент!\n\nза эти дни мы собрали небольшое письмо себе в будущее — с мечтами, мыслями и пожеланиями, которые однажды будет интересно перечитать.\n\nсохрани его, чтобы 31 декабря 2027 года вернуться к этому моменту и посмотреть, как много изменилось.\n\nс наступающим новым годом, Первый! пусть впереди будет много поводов гордиться собой, смелых мечтаний и счастливых моментов. до встречи в 2027!")
def db():
 c=psycopg2.connect(DATABASE_URL)
 with c.cursor() as q:
  q.execute("CREATE TABLE IF NOT EXISTS users(user_id BIGINT PRIMARY KEY,chat_id BIGINT NOT NULL,first_name TEXT,username TEXT)")
  q.execute("CREATE TABLE IF NOT EXISTS answers(user_id BIGINT,day INT,answer TEXT,PRIMARY KEY(user_id,day))")
  q.execute("CREATE TABLE IF NOT EXISTS sent(day INT PRIMARY KEY)")
 c.commit(); return c
def tg(method,**data):
 r=requests.post(f"{BASE}/{method}",json=data,timeout=25); r.raise_for_status()
 j=r.json()
 if not j.get("ok"): raise RuntimeError(j)
 return j.get("result")
def menu(day=31):
 return {"inline_keyboard":[[{"text":f"{d} декабря — {TASKS[d][0]}","callback_data":f"answer:{d}"}] for d in range(28,day+1)]}
def send(chat,text,markup=None):
 args={"chat_id":chat,"text":text}
 if markup: args["reply_markup"]=markup
 return tg("sendMessage",**args)
def build_letter(user_id):
 with db() as c:
  with c.cursor() as q: q.execute("SELECT day,answer FROM answers WHERE user_id=%s",(user_id,)); answers=dict(q.fetchall())
 im=Image.new("RGB",(1200,1200),(250,239,242)); d=ImageDraw.Draw(im)
 try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",25); small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",22)
 except: font=small=ImageFont.load_default()
 d.text((70,35),"МОЁ ПИСЬМО СЕБЕ В 2027",font=small,fill="#754b5d")
 for i,day in enumerate((28,29,30,31)):
  x=65+(i%2)*560; y=110+(i//2)*540
  d.rounded_rectangle((x,y,x+510,y+490),radius=28,fill="#fff9fb",outline="#e7cbd6",width=3)
  d.text((x+25,y+22),f"{day} декабря",font=small,fill="#b1778f")
  words=(answers.get(day,"ответ пока не добавлен") or "").split()
  lines=[]; line=""
  for word in words:
   cand=(line+" "+word).strip()
   if d.textbbox((0,0),cand,font=font)[2] < 450: line=cand
   else:
    if line: lines.append(line)
    line=word
  if line: lines.append(line)
  for n,line in enumerate(lines[:15]): d.text((x+25,y+75+n*34),line,font=font,fill="#4b363f")
 b=BytesIO(); im.save(b,format="PNG"); b.seek(0); return b
def photo(chat,bio,caption):
 requests.post(f"{BASE}/sendPhoto",data={"chat_id":chat,"caption":caption},files={"photo":("letter.png",bio,"image/png")},timeout=40).raise_for_status()
def process(update):
 if "message" in update:
  m=update["message"]; chat=m["chat"]["id"]; user=m.get("from",{}); uid=user.get("id")
  if "text" not in m:return
  t=m["text"].strip()
  if t.startswith("/start"):
   with db() as c:
    with c.cursor() as q:q.execute("INSERT INTO users VALUES(%s,%s,%s,%s) ON CONFLICT(user_id) DO UPDATE SET chat_id=EXCLUDED.chat_id,first_name=EXCLUDED.first_name,username=EXCLUDED.username",(uid,chat,user.get("first_name",""),user.get("username","")))
   send(chat,INTRO); send(chat,"когда будешь готов, выбери задание. новые вопросы будут приходить каждый день в 13:00 по московскому времени.",menu(datetime.now(TZ).day if datetime.now(TZ).month==12 and 28<=datetime.now(TZ).day<=31 else 31)); return
  if t=="/answer": send(chat,"выбери вопрос, на который хочешь ответить или который хочешь изменить:",menu()); return
  if t=="/letter":
   bio=build_letter(uid); photo(chat,bio,"твоё письмо себе в будущее. ответы можно дополнить через /answer."); return
  with db() as c:
   with c.cursor() as q:q.execute("SELECT day FROM answers WHERE user_id=%s ORDER BY day DESC LIMIT 1",(uid,)); row=q.fetchone()
  # State for a pending answer is tracked via a lightweight per-user table.
  with db() as c:
   with c.cursor() as q:q.execute("SELECT day FROM pending WHERE user_id=%s",(uid,)); p=q.fetchone()
  if p:
   if len(t)>2500: send(chat,"ответ слишком длинный — сократи его до 2500 символов."); return
   with db() as c:
    with c.cursor() as q:q.execute("INSERT INTO answers VALUES(%s,%s,%s) ON CONFLICT(user_id,day) DO UPDATE SET answer=EXCLUDED.answer",(uid,p[0],t)); q.execute("DELETE FROM pending WHERE user_id=%s",(uid,))
   send(chat,"ответ сохранён. можешь вернуться к нему позже и отредактировать.")
   if p[0]==31: photo(chat,build_letter(uid),OUTRO)
  return
 if "callback_query" in update:
  cq=update["callback_query"]; data=cq["data"]; tg("answerCallbackQuery",callback_query_id=cq["id"])
  if data.startswith("answer:"):
   day=int(data.split(":")[1]); uid=cq["from"]["id"]; chat=cq["message"]["chat"]["id"]
   if day>datetime.now(TZ).day and datetime.now(TZ).month==12: send(chat,"это задание откроется позже."); return
   with db() as c:
    with c.cursor() as q:
     q.execute("CREATE TABLE IF NOT EXISTS pending(user_id BIGINT PRIMARY KEY,day INT NOT NULL)")
     q.execute("INSERT INTO pending VALUES(%s,%s) ON CONFLICT(user_id) DO UPDATE SET day=EXCLUDED.day",(uid,day))
     q.execute("SELECT answer FROM answers WHERE user_id=%s AND day=%s",(uid,day)); prev=q.fetchone()
   title,prompt=TASKS[day]; old="\n\nтвой прошлый ответ:\n"+prev[0] if prev else ""
   send(chat,f"{title}\n\n{prompt}{old}\n\nотправь ответ одним сообщением. его можно будет изменить позже.")
def daily(day):
 title,prompt=TASKS[day]
 with db() as c:
  with c.cursor() as q:
   q.execute("CREATE TABLE IF NOT EXISTS sent(day INT PRIMARY KEY)")
   q.execute("SELECT 1 FROM sent WHERE day=%s",(day,))
   if q.fetchone(): return {"already_sent":True}
   q.execute("SELECT chat_id FROM users"); chats=[x[0] for x in q.fetchall()]
 for chat in chats:
  try: send(chat,f"день {day-27} из 4\n\n{title}\n\n{prompt}\n\nнажми кнопку, чтобы ответить.",{"inline_keyboard":[[{"text":"ответить на вопрос","callback_data":f"answer:{day}"}]]})
  except Exception: logging.exception("send failed chat=%s",chat)
 with db() as c:
  with c.cursor() as q:q.execute("INSERT INTO sent VALUES(%s) ON CONFLICT DO NOTHING",(day,))
 return {"sent":len(chats)}
@app.get("/")
def health(): return "advent bot alive"
@app.post("/telegram")
def webhook():
 if request.headers.get("X-Telegram-Bot-Api-Secret-Token")!=WEBHOOK_SECRET:return "forbidden",403
 process(request.get_json(force=True)); return "ok"
@app.post("/cron/<int:day>")
def cron(day):
 if request.headers.get("X-Cron-Secret")!=WEBHOOK_SECRET:return "forbidden",403
 if day not in TASKS:return "bad day",400
 return jsonify(daily(day))
@app.get("/health")
def status(): return jsonify(status="ok",time=datetime.now(TZ).isoformat())
if __name__=="__main__":
 db().close()
 port=int(os.getenv("PORT","10000"))
 app.run(host="0.0.0.0",port=port)
