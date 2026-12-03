"""General chart education; deterministic illustrations, no trading instructions."""
import asyncio
import io
import logging
import math
import os
import sqlite3
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

TZ = ZoneInfo('America/Bogota')
START = date(2026, 12, 1)
DESTINATIONS = ((-1001822808132, None), (-1001946870620, 8))
PATTERNS = (
 ('Martillo', 'Cuerpo pequeño y mecha inferior larga', 'Tras una caída, refleja rechazo de precios más bajos.', 'lower', True),
 ('Estrella fugaz', 'Cuerpo pequeño y mecha superior larga', 'Tras una subida, refleja rechazo de precios más altos.', 'upper', False),
 ('Envolvente alcista', 'El cuerpo verde envuelve al cuerpo rojo anterior', 'Tras una caída, muestra una reacción compradora.', 'engulf', True),
 ('Envolvente bajista', 'El cuerpo rojo envuelve al cuerpo verde anterior', 'Tras una subida, muestra una reacción vendedora.', 'engulf', False),
 ('Doji', 'Apertura y cierre muy próximos', 'Muestra equilibrio o indecisión; el contexto es fundamental.', 'doji', True),
 ('Martillo invertido', 'Cuerpo pequeño y mecha superior larga', 'Tras una caída, muestra un intento de recuperación.', 'upper', True),
 ('Hombre colgado', 'Cuerpo pequeño y mecha inferior larga', 'Tras una subida, revela presión vendedora dentro de la vela.', 'lower', False),
 ('Harami alcista', 'Cuerpo verde pequeño dentro del cuerpo rojo previo', 'Tras una caída, puede reflejar pérdida de impulso bajista.', 'harami', True),
)

def enabled():
 return os.getenv('CHART_LESSONS_ENABLED', 'true').lower() in ('true','1','yes')

def connect():
 root=Path(os.getenv('EDU_DATA_DIR','/data/education'));root.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(str(root/'chart_lessons.sqlite3'),timeout=15)
 db.execute('CREATE TABLE IF NOT EXISTS deliveries (day TEXT,chat INTEGER,thread INTEGER,status TEXT,message_id INTEGER,PRIMARY KEY(day,chat,thread))')
 db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT)')
 db.commit();return db

def due(now):
 now=now.astimezone(TZ)
 return now.date()>=START and now.weekday() in (1,3) and now.hour==16 and now.minute<15

def lesson_for(day):
 week=(day-START).days//7
 return ('indicators',week%5) if day.weekday()==1 else ('pattern',week%len(PATTERNS))

def ema(values,n):
 out=[float(values[0])]
 for v in values[1:]:out.append(out[-1]+2/(n+1)*(v-out[-1]))
 return out

def indicator_data(index):
 # A common warmup precedes every visible series; no arbitrary drawn indicators.
 falling=index in (1,3);false=index>=2
 values=[110-i*.10 for i in range(75)]
 tail=[102.6,102.35,102.2,102.45,102.1,102.4,102.8,103.2,103.05,103.65,104,103.8,104.5,105.1,104.9,105.65,106.2,106,106.7,107.3]
 if false:tail=tail[:12]+[103.6,103.2,102.8,102.4,102.0,101.7,101.3,101.0]
 values+=tail
 if falling:values=[220-v for v in values]
 a=ema(values,9);b=ema(values,21);e12=ema(values,12);e26=ema(values,26)
 mac=[p-q for p,q in zip(e12,e26)];sig=ema(mac,9);hist=[p-q for p,q in zip(mac,sig)]
 c=values[75:];o=[values[74]]+c[:-1]
 candles=[(op,max(op,cl)+.22,min(op,cl)-.23,cl) for op,cl in zip(o,c)]
 changes=[i for i in range(76,len(values)) if (a[i]>b[i]) != (a[i-1]>b[i-1])]
 cross=changes[0]-75
 return candles,a[75:],b[75:],mac[75:],sig[75:],hist[75:],cross

def pattern_data(index):
 name,subtitle,context,shape,bull=PATTERNS[index]
 # A continuous descent includes countertrend candles, as a price chart does.
 closes=[109.1,109.5,108.3,107.3,107.65,106.2,105.5]
 opens=[110]+closes[:-1]
 data=[(o,max(o,c)+.25,min(o,c)-.25,c) for o,c in zip(opens,closes)]
 if shape=='lower':data.append((105.4,105.83,103.9,105.75))
 elif shape=='upper':data.append((105.4,107.2,105.3,105.75))
 elif shape=='engulf':
  data[-1]=(106.2,106.5,105.1,105.5);data.append((105.3,106.7,105.1,106.5))
 elif shape=='harami':
  data[-1]=(107.1,107.3,104.8,105.0);data.append((105.4,106.5,105.2,106.2))
 else:data.append((105.5,106.4,104.4,105.52))
 # Subsequent illustrative candles provide context without detaching the pattern.
 previous=data[-1][3]
 for change in (.7,-.25,.95):
  close=previous+change
  data.append((previous,max(previous,close)+.22,min(previous,close)-.2,close))
  previous=close
 if not bull:
  data=[(220-o,220-l,220-h,220-c) for o,h,l,c in data]
  # Mirroring the trend must not invert the named pattern's wick direction.
  focus=len(data)-4;o,h,l,c=data[focus]
  if shape=='upper':data[focus]=(o,max(o,c)+1.45,min(o,c)-.1,c)
  elif shape=='lower':data[focus]=(o,max(o,c)+.08,min(o,c)-1.5,c)
 return data

def candle_layout(count,compact=False):
 step=min(95,1000/max(1,count-1)) if compact else 1200/max(1,count-1)
 width=step*.76 if compact else min(65,780/count)
 left=700-step*(count-1)/2 if compact else 100
 return left,step,width

def render(kind,index,signature_path):
 dark=kind=='indicators';bg='#090b10' if dark else '#faf9f6';fg='#f2f3f7' if dark else '#242131'
 purple='#c49aff' if dark else '#8142bb';gold='#f3cb69';green='#35d574' if dark else '#28a44d';red='#ff5365' if dark else '#e13b45'
 im=Image.new('RGB',(1400,1400),bg);d=ImageDraw.Draw(im)
 def text(x,y,s,size=30,fill=fg,center=False):
  font=ImageFont.truetype(str(Path(__file__).parent/'assets'/'DejaVuSans.ttf'),size=size)
  if center:x-=d.textbbox((0,0),s,font=font)[2]/2
  d.text((int(x),int(y)),s,font=font,fill=fill)
 def line(points,color,width=4):d.line([(int(x),int(y)) for x,y in points],fill=color,width=width)
 def draw_candles(data,top,bottom,compact=False):
  lows=[v[2] for v in data];highs=[v[1] for v in data];lo=min(lows)-.4;hi=max(highs)+.4
  left,step,w=candle_layout(len(data),compact)
  px=lambda i:left+i*step
  py=lambda v:bottom-(v-lo)/(hi-lo)*(bottom-top)
  for i,(o,h,l,c) in enumerate(data):
   x=px(i);color=green if c>=o else red
   line([(x,py(l)),(x,py(h))],color,4)
   y1,y2=sorted((py(o),py(c)));d.rectangle((int(x-w/2),int(y1),int(x+w/2),int(max(y2,y1+3))),fill=color)
  return px,py
 if dark and index==4:
  text(700,45,'RETROCESOS DE FIBONACCI',48,center=True)
  text(700,115,'Herramienta de niveles y estructura',33,purple,True)
  closes=[100,101,100.7,102,103.2,102.8,104.1,105.3,106,105.4,107,108,107.6,109,110,109.4,108.5,107.8,108.2,107.1]
  opens=[99.5]+closes[:-1]
  data=[(o,max(o,c)+.25,min(o,c)-.25,c) for o,c in zip(opens,closes)]
  px,py=draw_candles(data,300,920)
  low=min(v[2] for v in data[:2]);high=max(v[1] for v in data[:15])
  line([(px(0),py(low)),(px(14),py(high))],gold,3)
  for ratio,label in ((0,'0 %'),(.236,'23,6 %'),(.382,'38,2 %'),(.5,'50 %'),(.618,'61,8 %'),(1,'100 %')):
   y=py(high-ratio*(high-low));line([(100,y),(1300,y)],purple if ratio in (.382,.618) else '#687182',2)
   text(1040,y-30,label,25,gold)
  text(700,990,'Del mínimo al máximo del impulso alcista',29,center=True)
  text(700,1040,'Los porcentajes miden el retroceso desde el máximo.',27,center=True)
  text(700,1090,'50 % es una referencia convencional de retroceso.',27,center=True)
  text(700,1140,'Un nivel no garantiza un rebote.',27,center=True)
 elif dark:
  data,a,b,mac,sig,hist,cross=indicator_data(index)
  title='MEDIAS MÓVILES + MACD';false=index>=2;fall=index in (1,3)
  subtitle='Cuando el movimiento pierde fuerza' if false else 'Cómo leer un cambio de impulso'
  text(700,45,title,48,center=True);text(700,115,subtitle,33,purple,True)
  px,py=draw_candles(data,310,740)
  for arr,col in ((a,purple),(b,gold)):line([(px(i),py(v)) for i,v in enumerate(arr)],col,5)
  text(100,220,'EMA 9',27,purple);text(300,220,'EMA 21',27,gold)
  x=px(cross);y=py((a[cross]+b[cross])/2)
  d.ellipse((int(x-65),int(y-45),int(x+65),int(y+45)),outline=fg,width=3)
  text(700,270,'Cruce de medias',28,center=True);line([(700,305),(x,y-45)],fg,2)
  allv=mac+sig+hist+[0];lo=min(allv)-.07;hi=max(allv)+.15
  my=lambda v:1030-(v-lo)/(hi-lo)*220
  line([(80,my(0)),(1320,my(0))],'#646d79',2)
  for i,v in enumerate(hist):
   y1,y2=sorted((my(0),my(v)));d.rectangle((int(px(i)-18),int(y1),int(px(i)+18),int(max(y2,y1+1))),fill=green if v>=0 else red)
  for arr,col in ((mac,'#65cfff'),(sig,'#ffae65')):line([(px(i),my(v)) for i,v in enumerate(arr)],col,4)
  text(100,780,'MACD',25,'#65cfff');text(260,780,'Señal',25,'#ffae65');text(400,780,'Histograma',25,green)
  text(700,1080,'El movimiento se revirtió después del cruce.' if false else 'Después del cruce, el precio continuó '+('a la baja.' if fall else 'al alza.'),29,center=True)
  text(700,1125,'El histograma representa MACD menos su línea de señal.',26,center=True)
 else:
  name,subtitle,context,shape,bull=PATTERNS[index]
  text(700,45,'PATRÓN: '+name.upper(),45,center=True)
  # Short wrapped captions remain legible without overflowing.
  import textwrap
  for n,s in enumerate(textwrap.wrap(subtitle,62)):text(700,115+n*40,s,31,purple,True)
  data=pattern_data(index);px,py=draw_candles(data,340,870,compact=True)
  focus=len(data)-4;first=focus-1 if shape in ('engulf','harami') else focus
  y1=py(max(v[1] for v in data[first:focus+1]));y2=py(min(v[2] for v in data[first:focus+1]))
  d.ellipse((int(px(first)-48),int(y1-24),int(px(focus)+48),int(y2+24)),outline=purple,width=3)
  text(700,280,'Observa la vela resaltada',31,center=True)
  for n,s in enumerate(textwrap.wrap(context,64)):text(700,940+n*42,s,30,center=True)
  text(700,1070,'El contexto importa: el patrón también puede fallar.',28,center=True)
 text(700,1190,'Ejemplo ilustrativo · No garantiza movimientos futuros',23,fill=fg,center=True)
 with Image.open(signature_path) as source:
  signature=source.convert('RGBA');bounds=signature.getchannel('A').getbbox()
  if not bounds:raise ValueError('Firma vacía')
  signature=signature.crop(bounds);signature.thumbnail((570,125),Image.Resampling.LANCZOS)
  im.paste(signature,((1400-signature.width)//2,1250),signature)
 output=io.BytesIO();im.save(output,format='JPEG',quality=95);return output.getvalue()

def caption(kind,index):
 if kind=='pattern':
  name,subtitle,context,*_=PATTERNS[index]
  return f'📚 Patrón de velas: {name}\n\n{subtitle}. {context}\n\nSu presencia no confirma por sí sola un cambio de tendencia. Observa el contexto y los movimientos posteriores.\n\nEjemplo ilustrativo.\nJohanna Alegría | JOHAALETRADER'
 if index==4:
  return ('📐 Retrocesos de Fibonacci\n\nHerramienta de niveles: traza entre dos extremos del precio para observar posibles zonas de retroceso.\n\nEn un impulso alcista, del mínimo al máximo; en uno bajista, del máximo al mínimo. Referencias: 23,6 %, 38,2 %, 50 % y 61,8 %. El 50 % es convencional.\n\nVerifica la orientación de la escala. Un toque no garantiza rebote: revisa la estructura y el contexto.\n\nEjemplo ilustrativo.\nJohanna Alegría | JOHAALETRADER')
 false=index>=2;fall=index in (1,3)
 return ('📊 Medias móviles + MACD\n\nLa EMA 9 responde más rápido al precio que la EMA 21. El MACD compara dos medias y su histograma muestra la diferencia entre el MACD y su señal.\n\n'+
 ('En este ejemplo el cruce fue seguido por un movimiento que perdió fuerza y se revirtió.' if false else 'En este ejemplo, después del cruce, el movimiento continuó '+('a la baja.' if fall else 'al alza.'))+
 '\n\nAmbos dependen del precio: coincidir no garantiza continuidad.\n\nEjemplo ilustrativo.\nJohanna Alegría | JOHAALETRADER')

class LessonPublisher:
 def __init__(self,application,admin,signature_path,drafts):
  self.app=application;self.admin=admin;self.signature_path=signature_path;self.drafts=drafts;self.lock=asyncio.Lock();self.started=datetime.now(TZ)
 async def alert(self,text):
  try:await self.app.bot.send_message(chat_id=self.admin,text=text)
  except Exception:logging.warning('No se pudo entregar aviso de lecciones')
 async def verify(self,only_chat=None):
  me=await self.app.bot.get_me()
  for chat_id,thread in DESTINATIONS:
   if only_chat is not None and chat_id!=only_chat:continue
   chat=await self.app.bot.get_chat(chat_id);member=await self.app.bot.get_chat_member(chat_id,me.id)
   if chat.id!=chat_id or member.status not in ('administrator','creator','member'):raise ValueError('Destino sin permisos')
   if thread and (chat.type!='supergroup' or not chat.is_forum):raise ValueError('VIP no es foro')
   if not thread and (chat.type!='channel' or member.status not in ('administrator','creator') or (member.status=='administrator' and not member.can_post_messages)):raise ValueError('Sin permiso de publicar')
  logging.info('Lecciones: identidades y permisos verificados; VIP thread=8 según enlace autorizado')
 def collision(self,now):
  for draft in self.drafts.values():
   dt=draft.get('scheduled_at')
   if isinstance(dt,datetime):
    if dt.tzinfo is None:dt=dt.replace(tzinfo=TZ)
    if abs((dt-now).total_seconds())<7200:return True
  return False
 async def tick(self,context):
  now=datetime.now(TZ)
  if not enabled() or not due(now) or self.lock.locked():return
  # Never backfill a slot that had already passed when this process started.
  slot=now.replace(hour=16,minute=0,second=0,microsecond=0)
  if self.started>slot:return
  async with self.lock:
   day=now.date().isoformat()
   with connect() as db:
    if db.execute("SELECT value FROM settings WHERE key='paused'").fetchone()==('1',):return
    if db.execute('SELECT COUNT(*) FROM deliveries WHERE day=?',(day,)).fetchone()[0]==len(DESTINATIONS):return
   if self.collision(slot):
    with connect() as db:
     cur=db.execute("INSERT OR IGNORE INTO settings VALUES (?,?)",('collision:'+day,'1'))
    if cur.rowcount:await self.alert('⚠️ Lección de hoy suspendida: hay otra publicación manual a menos de dos horas. Las demás programaciones continúan.')
    return
   try:
    kind,index=lesson_for(now.date());image=await asyncio.to_thread(render,kind,index,self.signature_path)
   except Exception as exc:
    logging.warning('Preparación lecciones falló: %s',type(exc).__name__)
    with connect() as db:cur=db.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',('error:'+day,'1'))
    if cur.rowcount:await self.alert('⚠️ No se pudo preparar o verificar la lección. No se enviará sin imagen ni se cambiará de destino.')
    return
   for chat,thread in DESTINATIONS:
    try:await self.verify(chat)
    except Exception as exc:
     with connect() as db:cur=db.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',(f'permission:{day}:{chat}',type(exc).__name__))
     if cur.rowcount:await self.alert(f'⚠️ Lección: falta verificar acceso al destino {chat}, tema {thread or "canal"} ({type(exc).__name__}). Los otros destinos continúan.')
     continue
    with connect() as db:
     cur=db.execute("INSERT OR IGNORE INTO deliveries VALUES (?,?,?,'sending',NULL)",(day,chat,thread or 0))
    if not cur.rowcount:continue
    try:
     kwargs={'chat_id':chat,'photo':io.BytesIO(image),'caption':caption(kind,index)}
     if thread:kwargs['message_thread_id']=thread
     sent=await context.bot.send_photo(**kwargs)
     if thread and sent.message_thread_id!=thread:raise ValueError('Tema de respuesta inesperado')
    except Exception as exc:
     with connect() as db:db.execute("UPDATE deliveries SET status='uncertain' WHERE day=? AND chat=? AND thread=?",(day,chat,thread or 0))
     logging.warning('Envío lección no confirmado chat=%s thread=%s error=%s',chat,thread,type(exc).__name__)
     await self.alert(f'⚠️ Lección: envío no confirmado a {chat}, tema {thread or "canal"}. No se reintentará para evitar duplicados.')
    else:
     with connect() as db:db.execute("UPDATE deliveries SET status='sent',message_id=? WHERE day=? AND chat=? AND thread=?",(sent.message_id,day,chat,thread or 0))
     logging.info('Lección enviada chat=%s thread=%s message=%s',chat,thread,sent.message_id)
     await self.alert(f'✅ Lección publicada: {kind}, destino {chat}, tema {thread or "canal"}.')
 async def publish_guide_once(self,context):
  from telegram import InlineKeyboardButton,InlineKeyboardMarkup
  key='guide_2026_12_01_v1'
  if datetime.now(TZ).date()!=date(2026,12,1):return
  with connect() as db:
   if db.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone():return
  try:
   await self.verify(-1001946870620)
   image=(Path(__file__).parent/'assets'/'guia_indicadores_portada.jpg').read_bytes()
  except Exception as exc:
   await self.alert('⚠️ Guía VIP: no se pudo verificar acceso o portada; no se envió. '+type(exc).__name__);return
  with connect() as db:
   claim=db.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',(key,'sending'))
  if not claim.rowcount:return
  try:
   sent=await context.bot.send_photo(chat_id=-1001946870620,message_thread_id=8,photo=io.BytesIO(image),parse_mode='HTML',caption='<b>📚 Aprende a conocer tus indicadores</b>\n\nYa tienes una guía práctica para consultar qué mide cada herramienta, para qué sirve y cómo interpretar sus lecturas. 📊\n\nIncluye tendencia, impulso, volatilidad, volumen y <b>retrocesos de Fibonacci</b>.\n\n💜 Guárdala y aprende a tu ritmo, una herramienta a la vez.\n\n<b>Johanna Alegría | JOHAALETRADER</b>',reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton('📚 Ver guía de indicadores',url='https://telegra.ph/Guía-de-indicadores-aprende-a-leer-tus-gráficos--JOHAALETRADER-12-01')]]))
   if sent.chat.id!=-1001946870620 or sent.message_thread_id!=8:raise ValueError('Tema inesperado')
  except Exception as exc:
   with connect() as db:db.execute('UPDATE settings SET value=? WHERE key=?',('uncertain',key))
   await self.alert('⚠️ Guía VIP: envío no confirmado; no se repetirá para evitar duplicados. '+type(exc).__name__)
  else:
   with connect() as db:db.execute('UPDATE settings SET value=? WHERE key=?',('sent:'+str(sent.message_id),key))
   await self.alert('✅ Guía publicada con portada y botón en ESTRATEGIAS Y ARCHIVOS: https://t.me/c/1946870620/8/'+str(sent.message_id))
 async def repair_pattern_dec03(self,context):
  """Authorized media-only replacement of the two recorded December 3 lessons."""
  if datetime.now(TZ).date()!=date(2026,12,3):return
  from telegram import InputMediaPhoto
  day='2026-12-03'
  image=await asyncio.to_thread(render,'pattern',0,self.signature_path)
  for chat,thread in DESTINATIONS:
   key=f'pattern-compact-v1:{day}:{chat}'
   with connect() as db:
    row=db.execute('SELECT status,message_id FROM deliveries WHERE day=? AND chat=? AND thread=?',(day,chat,thread or 0)).fetchone()
    if not row or row[0]!='sent' or not row[1]:continue
    if db.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone():continue
   await self.verify(chat)
   with connect() as db:claim=db.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',(key,'editing'))
   if not claim.rowcount:continue
   try:
    result=await context.bot.edit_message_media(chat_id=chat,message_id=row[1],media=InputMediaPhoto(media=io.BytesIO(image),caption=caption('pattern',0)),read_timeout=60,write_timeout=60)
    if result.chat.id!=chat or result.message_id!=row[1] or (thread and result.message_thread_id!=thread) or result.caption!=caption('pattern',0) or not result.photo:raise ValueError('Edición no verificada')
   except Exception as exc:
    with connect() as db:db.execute('UPDATE settings SET value=? WHERE key=?',('uncertain',key))
    await self.alert('⚠️ Imagen de patrón: edición no confirmada en '+str(chat)+'. No se repetirá automáticamente. '+type(exc).__name__)
   else:
    with connect() as db:db.execute('UPDATE settings SET value=? WHERE key=?',('done:'+str(row[1]),key))
    logging.info('Patrón compacto editado chat=%s thread=%s message=%s',chat,thread,row[1])
    await self.alert('✅ Imagen del martillo corregida, sin nueva publicación: https://t.me/c/'+str(abs(chat))[3:]+'/'+(str(thread)+'/' if thread else '')+str(row[1]))
 async def command(self,update,context):
  if not update.effective_user or update.effective_user.id!=self.admin or update.effective_chat.type!='private':return
  arg=context.args[0].lower() if context.args else ''
  if arg=='verificar':
   results=[]
   for chat,thread in DESTINATIONS:
    try:
     await self.verify(chat)
     results.append(f'{chat} tema {thread or "canal"}: acceso correcto')
    except Exception as exc:results.append(f'{chat} tema {thread or "canal"}: acceso pendiente ({type(exc).__name__})')
   await update.effective_message.reply_text('\n'.join(results));return
  if arg in ('pausar','reanudar'):
   with connect() as db:db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('paused','1' if arg=='pausar' else '0'))
  with connect() as db:
   paused=db.execute("SELECT value FROM settings WHERE key='paused'").fetchone()==('1',)
   rows=db.execute('SELECT day,chat,thread,status FROM deliveries ORDER BY day DESC LIMIT 4').fetchall()
  await update.effective_message.reply_text('Lecciones: '+('PAUSADAS' if paused or not enabled() else 'PROGRAMADAS; cada destino se verifica antes de enviar')+'\nMartes 16:00: indicadores · Jueves 16:00: patrón\nColombia. Canal informativo y VIP tema 8.\n/lecciones pausar · /lecciones reanudar · /lecciones verificar\n'+str(rows))

async def startup(application,admin,signature_path,drafts):
 from telegram.ext import CommandHandler
 publisher=LessonPublisher(application,admin,signature_path,drafts)
 try:
  with connect():pass
  await publisher.verify()
 except Exception as exc:
  logging.warning('Lecciones: verificación inicial pendiente (%s)',type(exc).__name__)
  await publisher.alert('⚠️ Lecciones: verificación inicial pendiente; se comprobará de nuevo antes de publicar.')
 application.add_handler(CommandHandler('lecciones',publisher.command))
 application.job_queue.run_once(publisher.publish_guide_once,when=5,name='guide_authorized_20261201')
 application.job_queue.run_once(publisher.repair_pattern_dec03,when=12,name='pattern_media_authorized_20261203')
 application.job_queue.run_repeating(publisher.tick,interval=30,first=8,name='chart_lessons_automatic',job_kwargs={'max_instances':1,'coalesce':True})
 logging.info('Lecciones programadas: martes/jueves 16:00 America/Bogota, canal -1001822808132 y VIP -1001946870620 thread 8; enabled=%s',enabled())
