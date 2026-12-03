"""Seasonal direction for morning greetings only; Colombia date supplied by caller."""
DECORATIONS = (
 'un árbol de Navidad de tamaño medio, claramente visible, con luces cálidas y adornos discretos',
 'una guirnalda verde con lazos y luces cálidas, acompañada de una figura decorativa de reno; sin árbol',
 'una corona navideña, faroles y dos regalos decorativos; sin árbol',
 'una figura decorativa de Santa Claus junto a una guirnalda y pequeños adornos; sin árbol',
 'un pequeño trineo decorativo con regalos y luces navideñas; sin árbol',
 'un muñeco de nieve ornamental, hecho de cerámica o tela, con esferas y una guirnalda; sin árbol ni nieve real',
)

def direction(today, index):
 if today.month != 12:
  return {'theme':'', 'text':'', 'image':'', 'seasonal':False}
 decor = DECORATIONS[index % len(DECORATIONS)]
 occasion = 'christmas' if today.day in (24,25) else 'year_end' if today.day in (30,31) else 'december'
 if occasion == 'christmas':
  theme = ' Hoy es '+str(today.day)+' de diciembre: saludo de Feliz Navidad, alegría, cariño, buenos deseos y momentos bonitos para compartir.'
  text = ' Incluye literalmente Feliz Navidad en body. Desea bienestar, ilusión y alegría con energía cercana; no lo conviertas en un mensaje comercial.'
 elif occasion == 'year_end':
  theme = ' Buenos deseos de fin de año: prosperidad, éxito, bienestar, ilusión y energía positiva para el año que viene, sin prometer resultados financieros.'
  text = ' Menciona explícitamente el fin de año o el nuevo año en body. Agradece lo aprendido y anima a avanzar con esperanza, buenos deseos y motivación. No afirmes que ya es enero.'
  decor = 'luces cálidas, una guirnalda elegante y adornos discretos de celebración de fin de año, sin números ni letras'
 else:
  theme = ' Conserva la motivación cotidiana habitual, alegría, buenas energías e ilusión. La temática de temporada se expresa mediante emojis navideños, sin forzar menciones a diciembre o Navidad.'
  text = ' Escribe un saludo motivador natural, como el resto del año, con emojis navideños. No es obligatorio escribir diciembre, Navidad ni espíritu navideño; evita repetir esas referencias en cada saludo. No hables de cerrar el año ni de despedirlo fuera de las fechas especiales.'
 return {
  'seasonal':True,
  'occasion':occasion,
  'theme':theme,
  'text':(' ESTILO DE DICIEMBRE: '+text+
          ' Usa 2 o 3 emojis en total, al menos uno navideño como 🎄, 🎁, 🎅, 🦌 o 🔔; '
          'para fin de año puedes usar 🎉, 🥂 o ✨. Conserva energía, cercanía y motivación, sin repetir siempre lo mismo.'),
  'image':(' DECORACIÓN NAVIDEÑA OBLIGATORIA, visible y equilibrada: '+decor+'. '
           'Integra físicamente estos elementos en el escenario asignado, por ejemplo en una terraza, rincón o mesa en primer plano. '
           'No cambies el escenario ni repitas siempre un árbol. Adornos elegantes con presencia clara, sin saturar la composición. '
           'Renos, Santa, trineos y muñecos son objetos decorativos, nunca personas reales ni personajes gigantes. '
           'No añadas nieve al paisaje tropical ni ambientes invernales irreales. Mantén iluminación de mañana, fotografía realista y colores naturales. '
           'No añadas letras ni firma: la firma original se incorpora desde su archivo habitual.')
 }

def valid_body(body, seasonal, occasion=None):
 if not seasonal:
  return True
 text=body.casefold()
 if occasion == 'christmas':
  words = 'feliz navidad' in text
 elif occasion == 'year_end':
  words = any(word in text for word in ('fin de año','nuevo año','cerrar el año','cerramos el año','despedir el año','despedimos el año'))
 else:
  words = True  # Ordinary greetings express the seasonal theme through emojis.
 emojis = ('🎉','🥂','✨','🎄','🎁','🔔') if occasion == 'year_end' else ('🎄','🎁','🎅','🦌','🔔')
 return words and any(emoji in body for emoji in emojis)
