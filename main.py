from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape
import os, sqlite3, threading, time, json
from apscheduler.schedulers.background import BackgroundScheduler
from connectors import fetch_offers
from twilio.rest import Client as TwilioClient

BASE_DIR = os.path.dirname(__file__)
TEMPLATES = os.path.join(BASE_DIR, "templates")
env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(['html','xml']))

app = FastAPI()
app.mount('/static', StaticFiles(directory="static"), name='static')

DB = os.path.join(BASE_DIR, "data.db")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS offers (
        id TEXT PRIMARY KEY,
        title TEXT,
        price REAL,
        old_price REAL,
        discount_pct INTEGER,
        url TEXT,
        timestamp INTEGER
    )""")
    conn.commit()
    conn.close()

def load_config():
    if not os.path.exists(CONFIG_FILE):
        cfg = {'interval_minutes':30, 'min_discount':30, 'enable_shopee':True, 'enable_mercadolivre':True, 'enable_amazon':True}
        with open(CONFIG_FILE,'w') as f:
            json.dump(cfg,f)
        return cfg
    with open(CONFIG_FILE,'r') as f:
        return json.load(f)

def save_config(cfg):
    with open(CONFIG_FILE,'w') as f:
        json.dump(cfg,f)

init_db()
scheduler = BackgroundScheduler()
scheduler.start()

def store_offers(list_offers):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    for o in list_offers:
        try:
            c.execute("INSERT OR REPLACE INTO offers (id,title,price,old_price,discount_pct,url,timestamp) VALUES (?,?,?,?,?,?,?)",
                      (o['id'], o['title'], o['price'], o.get('old_price') or o['price'], o.get('discount_pct') or 0, o['url'], int(time.time())))
        except Exception as e:
            print('db insert err',e)
    conn.commit()
    conn.close()

def get_offers(limit=50):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id,title,price,old_price,discount_pct,url FROM offers ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return [{'id':r[0],'title':r[1],'price':r[2],'old_price':r[3],'discount_pct':r[4],'url':r[5]} for r in rows]

def job_fetch_and_store():
    cfg = load_config()
    try:
        offers = fetch_offers(cfg)
    except Exception as e:
        print('fetch err', e); offers = []
    if offers:
        store_offers(offers)

# scheduler control
def schedule_job():
    cfg = load_config()
    interval = int(cfg.get('interval_minutes') or 30)
    scheduler.remove_all_jobs()
    scheduler.add_job(job_fetch_and_store, 'interval', minutes=interval, id='fetcher')
    print('scheduled every', interval, 'minutes')

@app.get('/', response_class=HTMLResponse)
async def index(request: Request):
    cfg = load_config()
    offers = get_offers(20)
    tpl = env.get_template('index.html')
    return HTMLResponse(tpl.render(config=cfg, offers=offers))

@app.get('/config', response_class=HTMLResponse)
async def get_config(request: Request):
    cfg = load_config()
    tpl = env.get_template('config.html')
    return HTMLResponse(tpl.render(config=cfg))

@app.post('/config')
async def post_config(request: Request):
    form = await request.form()
    cfg = load_config()
    # pull values
    cfg['interval_minutes'] = int(form.get('interval_minutes') or 30)
    cfg['min_discount'] = int(form.get('min_discount') or 30)
    cfg['enable_shopee'] = True if form.get('enable_shopee') else False
    cfg['enable_mercadolivre'] = True if form.get('enable_mercadolivre') else False
    cfg['enable_amazon'] = True if form.get('enable_amazon') else False
    # twilio
    cfg['TWILIO_ACCOUNT_SID'] = form.get('TWILIO_ACCOUNT_SID') or cfg.get('TWILIO_ACCOUNT_SID')
    cfg['TWILIO_AUTH_TOKEN'] = form.get('TWILIO_AUTH_TOKEN') or cfg.get('TWILIO_AUTH_TOKEN')
    cfg['TWILIO_WHATSAPP_FROM'] = form.get('TWILIO_WHATSAPP_FROM') or cfg.get('TWILIO_WHATSAPP_FROM')
    cfg['send_to'] = form.get('send_to') or cfg.get('send_to')
    save_config(cfg)
    # (re)schedule
    schedule_job()
    return RedirectResponse(url='/', status_code=303)

@app.post('/start')
async def start_job():
    schedule_job()
    return RedirectResponse(url='/', status_code=303)

@app.post('/stop')
async def stop_job():
    scheduler.remove_all_jobs()
    return RedirectResponse(url='/', status_code=303)

def send_whatsapp_message(cfg, to, body):
    sid = cfg.get('TWILIO_ACCOUNT_SID')
    token = cfg.get('TWILIO_AUTH_TOKEN')
    from_ = cfg.get('TWILIO_WHATSAPP_FROM')
    if not (sid and token and from_):
        raise Exception('Twilio not configured')
    client = TwilioClient(sid, token)
    message = client.messages.create(body=body, from_=from_, to=to)
    return message.sid

@app.post('/send_sample')
async def send_sample(request: Request):
    form = await request.form()
    to = form.get('to')
    cfg = load_config()
    try:
        sid = send_whatsapp_message(cfg, to, 'Teste: esse é um envio de exemplo do bot de ofertas.')
        print('sent', sid)
    except Exception as e:
        print('send err', e)
    return RedirectResponse(url='/', status_code=303)

@app.get('/offers', response_class=HTMLResponse)
async def view_offers():
    offers = get_offers(200)
    tpl = env.get_template('offers.html')
    return HTMLResponse(tpl.render(offers=offers))

@app.post('/send_bulk')
async def send_bulk(request: Request):
    form = await request.form()
    header = form.get('header') or 'Ofertas do dia:'
    cfg = load_config()
    offers = get_offers(50)
    if not cfg.get('send_to'):
        return RedirectResponse(url='/offers', status_code=303)
    body_lines = [header, '']
    for o in offers:
        body_lines.append(f"{o['title']} - R$ {o['price']} (de R$ {o['old_price']}) - {o['discount_pct']}%\n{ o['url'] }")
    body = "\n\n".join(body_lines)
    try:
        send_whatsapp_message(cfg, cfg['send_to'], body)
    except Exception as e:
        print('send bulk err', e)
    return RedirectResponse(url='/offers', status_code=303)

# ensure scheduler is set initially using saved config
try:
    schedule_job()
except Exception as e:
    print('schedule init err', e)
