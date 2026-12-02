import asyncio,sqlite3,tempfile,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime,timezone,timedelta
from unittest.mock import AsyncMock,patch
import greeting_repair_dec02 as m
class Media:
 def __init__(self,**kw):self.__dict__.update(kw)
class Tests(unittest.TestCase):
 def test_edits_same_message_preserves_delivery_and_runs_once(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'test.sqlite'
   def db():return sqlite3.connect(path)
   with db() as c:
    c.execute('CREATE TABLE posts(day TEXT,title TEXT,caption TEXT,updated REAL,status TEXT,message_id INTEGER,image BLOB)')
    c.execute('INSERT INTO posts VALUES (?,?,?,?,?,?,?)',('greeting:2026-12-02','Old','Old caption',0,'sent',123,None))
    c.execute('INSERT INTO posts VALUES (?,?,?,?,?,?,?)',('preview:greeting:christmas-repair-2026-12-02','New','🎄 Diciembre',0,'ready',None,b'image'))
   def get(key):
    c=db();c.row_factory=sqlite3.Row;row=c.execute('SELECT * FROM posts WHERE day=?',(key,)).fetchone();c.close();return row
   services=SimpleNamespace(EDU_TZ=timezone(timedelta(hours=-5)),TARGET_CHAT_ID=-1001822808132,edu_get=get,edu_db=db,edu_alert=AsyncMock(),edu_claim=lambda key:True,greeting_generate=lambda *a:None,edu_safe_error=lambda e:type(e).__name__)
   bot=SimpleNamespace(edit_message_media=AsyncMock(return_value=SimpleNamespace(chat=SimpleNamespace(id=-1001822808132),message_id=123,caption='🎄 Diciembre')))
   clock=SimpleNamespace(now=lambda tz:datetime(2026,12,2,12,tzinfo=tz))
   with patch.dict(sys.modules,{'telegram':SimpleNamespace(InputMediaPhoto=Media)}),patch.object(m,'datetime',clock):
    asyncio.run(m.repair(SimpleNamespace(bot=bot),services));asyncio.run(m.repair(SimpleNamespace(bot=bot),services))
   self.assertEqual(bot.edit_message_media.call_count,1)
   self.assertEqual(bot.edit_message_media.call_args.kwargs['message_id'],123)
   self.assertEqual(get('greeting:2026-12-02')['status'],'sent')
   self.assertEqual(get('greeting:2026-12-02')['caption'],'🎄 Diciembre')
 def test_other_date_never_edits(self):
  services=SimpleNamespace(EDU_TZ=timezone.utc)
  bot=SimpleNamespace(edit_message_media=AsyncMock())
  with patch.dict(sys.modules,{'telegram':SimpleNamespace(InputMediaPhoto=Media)}),patch.object(m,'datetime',SimpleNamespace(now=lambda tz:datetime(2026,12,3,tzinfo=tz))):
   asyncio.run(m.repair(SimpleNamespace(bot=bot),services))
  bot.edit_message_media.assert_not_called()
if __name__=='__main__':unittest.main()
