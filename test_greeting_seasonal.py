import ast,base64,json,unittest
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import greeting_seasonal as seasonal

class DB:
 def __init__(self):self.saved=None
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def execute(self,sql,args=()):
  self.sql=sql
  if sql.startswith('UPDATE'):self.saved=args
  return self
 def fetchall(self):return []
 def fetchone(self):return (1,)

class ChristmasGreetingTests(unittest.TestCase):
 def test_december_rotation_and_other_months(self):
  variants=[seasonal.direction(date(2026,12,3),i)['image'] for i in range(6)]
  self.assertEqual(len(set(variants)),6)
  self.assertIn('árbol',variants[0])
  for text in variants:self.assertIn('sin saturar',text)
  for month in (1,11):
   self.assertEqual(seasonal.direction(date(2027,month,2),0),{'theme':'','text':'','image':'','seasonal':False})
 def test_year_end_only_on_31(self):
  self.assertEqual(seasonal.direction(date(2026,12,30),1)['occasion'],'year_end')
  self.assertEqual(seasonal.direction(date(2026,12,31),1)['occasion'],'year_end')
 def test_december_requires_emoji_not_season_words(self):
  self.assertFalse(seasonal.valid_body('Buenos días ☀️',True))
  self.assertFalse(seasonal.valid_body('Feliz diciembre ☀️',True))
  self.assertTrue(seasonal.valid_body('Buenos días 🎄',True))
  self.assertTrue(seasonal.valid_body('Diciembre con alegría 🎄',True))
  self.assertTrue(seasonal.valid_body('Buenos días ☀️',False))
 def test_special_dates_and_january(self):
  for day in (24,25):
   self.assertEqual(seasonal.direction(date(2026,12,day),1)['occasion'],'christmas')
   self.assertTrue(seasonal.valid_body('🎄 ¡Feliz Navidad!',True,'christmas'))
   self.assertFalse(seasonal.valid_body('🎄 Feliz diciembre',True,'christmas'))
  for day in (30,31):
   self.assertEqual(seasonal.direction(date(2026,12,day),1)['occasion'],'year_end')
   self.assertTrue(seasonal.valid_body('🎉 Buenos deseos para el nuevo año',True,'year_end'))
   self.assertFalse(seasonal.valid_body('🎄 Feliz Navidad',True,'year_end'))
  self.assertFalse(seasonal.direction(date(2027,1,1),1)['seasonal'])
 def run_generate(self,month,body):
  source=Path(__file__).with_name('main_post_bot.py').read_text()
  tree=ast.parse(source);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='greeting_generate')
  module=ast.Module(body=[fn],type_ignores=[])
  db=DB();calls=[];image_calls=[]
  def api(endpoint,payload):
   calls.append(payload)
   return {'choices':[{'message':{'content':json.dumps({'title':'Buenos días','body':body,'image_prompt':'Playa tropical luminosa'})}}]}
  def image(payload):
   image_calls.append(payload);return {'data':[{'b64_json':base64.b64encode(b'image').decode()}]}
  clock=SimpleNamespace(now=lambda tz:datetime(2026,month,3,8,tzinfo=tz))
  signature=Mock(return_value=b'branded-original')
  import os
  ns={'edu_db':lambda:db,'datetime':clock,'timezone':timezone,'EDU_TZ':timezone(timedelta(hours=-5)),
      'edu_api':api,'edu_reference_image':image,'edu_apply_signature':signature,'base64':base64,'json':json,'os':os}
  exec(compile(module,'greeting_generate','exec'),ns)
  error=None
  try:ns['greeting_generate']('greeting:test',False)
  except RuntimeError as exc:error=exc
  return calls,image_calls,signature,db,error
 def test_actual_generator_enforces_decor_and_preserves_signature(self):
  body='🎄 Diciembre nos invita a comenzar con alegría y buenas energías. Elige una tarea sencilla que puedas completar esta mañana y disfruta cada pequeño avance.\n\n🎁 ¡Vamos con toda! Anota ese primer paso y ponlo en marcha hoy para regalarte un día lleno de motivación.'
  calls,images,signature,db,error=self.run_generate(12,body)
  self.assertIsNone(error)
  self.assertIn('ESTILO DE DICIEMBRE',calls[0]['messages'][0]['content'])
  self.assertIn('DECORACIÓN NAVIDEÑA OBLIGATORIA',images[0]['prompt'])
  self.assertIn('guirnalda verde',images[0]['prompt'])
  signature.assert_called_once_with(b'image',greeting=True)
  self.assertIn('Johanna Alegría | JOHAALETRADER',db.saved[1])
 def test_actual_generator_retries_then_rejects_generic_december(self):
  body='☀️ ¡Buenos días! Hoy tienes una nueva oportunidad para avanzar con alegría. Elige una tarea sencilla y empieza por ese primer paso.\n\n🚀 Anótalo y ponlo en marcha con energía para disfrutar de tus avances.'
  calls,images,signature,db,error=self.run_generate(12,body)
  self.assertIsNotNone(error);self.assertEqual(len(calls),2);self.assertFalse(images);signature.assert_not_called()
 def test_actual_generator_accepts_motivation_without_season_words(self):
  body='🎄 ¡Buenos días! Hoy tienes una nueva oportunidad para avanzar con alegría. Elige una tarea sencilla y empieza por ese primer paso.\n\n🎁 Anótalo y ponlo en marcha con energía para disfrutar de tus avances.'
  calls,images,signature,db,error=self.run_generate(12,body)
  self.assertIsNone(error);self.assertEqual(len(calls),1)
  self.assertIn('DECORACIÓN NAVIDEÑA OBLIGATORIA',images[0]['prompt'])
  self.assertIn('No es obligatorio escribir diciembre',calls[0]['messages'][0]['content'])
 def test_non_december_generation_keeps_normal_style(self):
  body='☀️ ¡Buenos días! Hoy tienes una nueva oportunidad para avanzar con alegría. Elige una tarea sencilla y empieza por ese primer paso.\n\n🚀 Anótalo y ponlo en marcha con energía para disfrutar de tus avances.'
  calls,images,signature,db,error=self.run_generate(11,body)
  self.assertIsNone(error)
  self.assertNotIn('ESTILO DE DICIEMBRE',calls[0]['messages'][0]['content'])
  self.assertNotIn('DECORACIÓN NAVIDEÑA OBLIGATORIA',images[0]['prompt'])
if __name__=='__main__':unittest.main()
