"""One-time authorized edit of Dec 2 morning greeting, never a new publication."""
import asyncio
import io
import json
from datetime import datetime

async def repair(context, services):
 from telegram import InputMediaPhoto
 now = datetime.now(services.EDU_TZ)
 if now.date().isoformat() != '2026-12-02':
  return
 if int(services.TARGET_CHAT_ID) != -1001822808132:
  return
 source_key = 'greeting:2026-12-02'
 preview_key = 'preview:greeting:christmas-repair-2026-12-02'
 row = services.edu_get(source_key)
 if not row or row['status'] != 'sent' or not row['message_id']:
  await services.edu_alert(context.bot,'⚠️ No se encontró el saludo de hoy confirmado; no se publicó ni editó nada.')
  return
 message_id = row['message_id']
 with services.edu_db() as db:
  db.execute('CREATE TABLE IF NOT EXISTS greeting_repairs (id TEXT PRIMARY KEY,status TEXT,original TEXT)')
  claimed = db.execute('INSERT OR IGNORE INTO greeting_repairs VALUES (?,?,?)',
    (source_key,'preparing',json.dumps({'title':row['title'],'caption':row['caption'],'message_id':message_id}))).rowcount
 if not claimed:
  return
 try:
  if not services.edu_claim(preview_key):
   raise RuntimeError('No se pudo reservar la preparación del saludo')
  await asyncio.to_thread(services.greeting_generate,preview_key,False)
  prepared = services.edu_get(preview_key)
  if not prepared or prepared['status'] != 'ready' or not prepared['image']:
   raise RuntimeError('El saludo navideño no quedó preparado')
  with services.edu_db() as db:
   db.execute('UPDATE greeting_repairs SET status=? WHERE id=?',('editing',source_key))
  photo=io.BytesIO(prepared['image']);photo.name='saludo_navideno.jpg'
  edited = await context.bot.edit_message_media(chat_id=services.TARGET_CHAT_ID,message_id=message_id,
    media=InputMediaPhoto(media=photo,caption=prepared['caption']),read_timeout=120,write_timeout=120)
  if int(edited.chat.id)!=-1001822808132 or edited.message_id!=message_id or edited.caption!=prepared['caption']:
   raise RuntimeError('La respuesta de Telegram no confirmó la edición esperada')
  with services.edu_db() as db:
   db.execute('UPDATE posts SET title=?,caption=?,updated=? WHERE day=? AND status=? AND message_id=?',
     (prepared['title'],prepared['caption'],now.timestamp(),source_key,'sent',message_id))
   db.execute('UPDATE greeting_repairs SET status=? WHERE id=?',('done',source_key))
   db.execute('UPDATE posts SET image=NULL WHERE day=?',(preview_key,))
  await services.edu_alert(context.bot,'✅ Saludo de hoy editado con Navidad, imagen y firma habitual: https://t.me/JohaaleTrader_es/'+str(message_id))
 except Exception as exc:
  with services.edu_db() as db:
   db.execute('UPDATE greeting_repairs SET status=? WHERE id=?',('not_confirmed',source_key))
  await services.edu_alert(context.bot,'⚠️ La edición navideña de hoy no quedó confirmada. No se reenviará ni se creará otro mensaje. '+services.edu_safe_error(exc))
