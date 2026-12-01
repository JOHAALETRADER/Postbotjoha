import asyncio
import io
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from PIL import Image
import chart_lessons as m

class LessonsTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.env=patch.dict(os.environ,{'EDU_DATA_DIR':self.temp.name});self.env.start();self.addCleanup(self.env.stop)
 def test_schedule_and_timezone(self):
  self.assertTrue(m.due(datetime(2026,12,1,21,0,tzinfo=m.ZoneInfo('UTC'))))
  self.assertTrue(m.due(datetime(2026,12,3,16,14,tzinfo=m.TZ)))
  for day,hour,minute in [(1,15,59),(1,16,15),(2,16,0),(4,16,0)]:
   self.assertFalse(m.due(datetime(2026,12,day,hour,minute,tzinfo=m.TZ)))
  self.assertFalse(m.due(datetime(2026,11,26,16,tzinfo=m.TZ)))
 def test_catalog_rotation(self):
  day=m.START
  self.assertEqual([m.lesson_for(day+timedelta(weeks=i))[1] for i in range(5)],[0,1,2,3,4])
  self.assertEqual([m.lesson_for(day+timedelta(days=2,weeks=i))[1] for i in range(8)],list(range(8)))
 def test_math_and_candles(self):
  for i in range(4):
   data,a,b,mac,sig,hist,cross=m.indicator_data(i)
   self.assertTrue(0<cross<len(data))
   for v,s,h in zip(mac,sig,hist):self.assertAlmostEqual(h,v-s)
   for o,h,l,c in data:self.assertTrue(l<=min(o,c)<=max(o,c)<=h)
  for i in range(len(m.PATTERNS)):
   for o,h,l,c in m.pattern_data(i):self.assertTrue(l<=min(o,c)<=max(o,c)<=h)
 def test_captions_fit_telegram(self):
  for kind,n in [('indicators',5),('pattern',len(m.PATTERNS))]:
   for i in range(n):self.assertLessEqual(len(m.caption(kind,i).encode('utf-16-le'))//2,1024)
 def test_render_all(self):
  sig=Path(self.temp.name)/'sig.png';Image.new('RGBA',(100,30),(200,170,20,180)).save(sig)
  for kind,n in [('indicators',5),('pattern',len(m.PATTERNS))]:
   for i in range(n):
    im=Image.open(io.BytesIO(m.render(kind,i,sig)))
    self.assertEqual(im.size,(1400,1400))
    self.assertLess(im.getpixel((0,0))[0],20) if kind=='indicators' else self.assertGreater(im.getpixel((0,0))[0],240)
 def test_ledger_unique_per_destination(self):
  with m.connect() as db:
   for _ in range(2):
    for chat,thread in m.DESTINATIONS:db.execute("INSERT OR IGNORE INTO deliveries VALUES (?,?,?,'sending',NULL)",('2026-12-01',chat,thread or 0))
   self.assertEqual(db.execute('SELECT COUNT(*) FROM deliveries').fetchone()[0],2)
 def test_no_restart_backfill(self):
  bot=SimpleNamespace(send_photo=AsyncMock())
  pub=m.LessonPublisher(SimpleNamespace(bot=bot),1,'unused',{})
  pub.started=datetime(2026,12,1,16,1,tzinfo=m.TZ)
  with patch.object(m,'datetime') as clock:
   clock.now.return_value=pub.started
   asyncio.run(pub.tick(SimpleNamespace(bot=bot)))
  bot.send_photo.assert_not_called()
 def test_partial_failure_not_duplicated(self):
  now=datetime(2026,12,1,16,0,tzinfo=m.TZ)
  bot=SimpleNamespace(send_photo=AsyncMock(side_effect=[SimpleNamespace(message_id=12),RuntimeError()]),send_message=AsyncMock())
  pub=m.LessonPublisher(SimpleNamespace(bot=bot),1,'unused',{});pub.started=now-timedelta(minutes=1);pub.verify=AsyncMock()
  with patch.object(m,'datetime') as clock,patch.object(m,'render',return_value=b'jpg'):
   clock.now.return_value=now
   asyncio.run(pub.tick(SimpleNamespace(bot=bot)));asyncio.run(pub.tick(SimpleNamespace(bot=bot)))
  self.assertEqual(bot.send_photo.call_count,2)
  self.assertNotIn('message_thread_id',bot.send_photo.call_args_list[0].kwargs)
  self.assertEqual(bot.send_photo.call_args_list[1].kwargs['message_thread_id'],8)
  with m.connect() as db:self.assertEqual(sorted(r[0] for r in db.execute('SELECT status FROM deliveries')),['sent','uncertain'])
 def test_manual_collision(self):
  now=datetime(2026,12,1,16,tzinfo=m.TZ)
  pub=m.LessonPublisher(None,1,'unused',{1:{'scheduled_at':now+timedelta(minutes=80)}})
  self.assertTrue(pub.collision(now));pub.drafts[1]['scheduled_at']=now+timedelta(hours=3);self.assertFalse(pub.collision(now))
 def test_missing_vip_access_keeps_public_delivery(self):
  now=datetime(2026,12,1,16,tzinfo=m.TZ)
  bot=SimpleNamespace(send_photo=AsyncMock(return_value=SimpleNamespace(message_id=15)),send_message=AsyncMock())
  pub=m.LessonPublisher(SimpleNamespace(bot=bot),1,'unused',{});pub.started=now-timedelta(minutes=1)
  pub.verify=AsyncMock(side_effect=[None,RuntimeError()])
  with patch.object(m,'datetime') as clock,patch.object(m,'render',return_value=b'jpg'):
   clock.now.return_value=now;asyncio.run(pub.tick(SimpleNamespace(bot=bot)))
  self.assertEqual(bot.send_photo.call_count,1)
  self.assertEqual(bot.send_photo.call_args.kwargs['chat_id'],-1001822808132)

 def test_guide_once_destination_button_and_dedup(self):
  now=datetime(2026,12,1,12,tzinfo=m.TZ)
  sent=SimpleNamespace(message_id=99,message_thread_id=8,chat=SimpleNamespace(id=-1001946870620))
  bot=SimpleNamespace(send_photo=AsyncMock(return_value=sent),send_message=AsyncMock())
  pub=m.LessonPublisher(SimpleNamespace(bot=bot),1,'unused',{});pub.verify=AsyncMock()
  button=lambda text,url:SimpleNamespace(text=text,url=url)
  markup=lambda rows:SimpleNamespace(inline_keyboard=rows)
  with patch.dict('sys.modules',{'telegram':SimpleNamespace(InlineKeyboardButton=button,InlineKeyboardMarkup=markup)}),patch.object(m,'datetime') as clock:
   clock.now.return_value=now
   asyncio.run(pub.publish_guide_once(SimpleNamespace(bot=bot)))
   asyncio.run(pub.publish_guide_once(SimpleNamespace(bot=bot)))
  self.assertEqual(bot.send_photo.call_count,1)
  args=bot.send_photo.call_args.kwargs
  self.assertEqual((args['chat_id'],args['message_thread_id']),(-1001946870620,8))
  self.assertIn('telegra.ph',args['reply_markup'].inline_keyboard[0][0].url)
  with m.connect() as db:self.assertEqual(db.execute("SELECT value FROM settings WHERE key='guide_2026_12_01_v1'").fetchone(),('sent:99',))
 def test_guide_uncertain_is_not_retried(self):
  now=datetime(2026,12,1,12,tzinfo=m.TZ)
  bot=SimpleNamespace(send_photo=AsyncMock(side_effect=RuntimeError()),send_message=AsyncMock())
  pub=m.LessonPublisher(SimpleNamespace(bot=bot),1,'unused',{});pub.verify=AsyncMock()
  fake=SimpleNamespace(InlineKeyboardButton=lambda *a,**kw:None,InlineKeyboardMarkup=lambda *a:None)
  with patch.dict('sys.modules',{'telegram':fake}),patch.object(m,'datetime') as clock:
   clock.now.return_value=now
   asyncio.run(pub.publish_guide_once(SimpleNamespace(bot=bot)))
   asyncio.run(pub.publish_guide_once(SimpleNamespace(bot=bot)))
  self.assertEqual(bot.send_photo.call_count,1)
  with m.connect() as db:self.assertEqual(db.execute("SELECT value FROM settings WHERE key='guide_2026_12_01_v1'").fetchone(),('uncertain',))

if __name__=='__main__':unittest.main()
