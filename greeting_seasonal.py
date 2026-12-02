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
 return {
  'seasonal':True,
  'theme':' Integra la alegría de diciembre y la época navideña, buenas energías, ilusión y motivación cotidiana.',
  'text':(' ESTILO DE DICIEMBRE: incluye una referencia explícita y natural a diciembre, Navidad o la época navideña en body. '
          'Usa 2 o 3 emojis en total y al menos uno claramente navideño, como 🎄, 🎁, 🎅, 🦌 o 🔔. '
          'Conserva energía, cercanía y motivación, sin repetir una felicitación idéntica cada mañana. '
          + ('Hoy sí puedes mencionar el cierre del año, sin promesas financieras.' if today.day == 31 else
             'No hables de cerrar el año ni de despedirlo: celebra la época que estamos viviendo.')),
  'image':(' DECORACIÓN NAVIDEÑA OBLIGATORIA, visible y equilibrada: '+decor+'. '
           'Integra físicamente estos elementos en el escenario asignado, por ejemplo en una terraza, rincón o mesa en primer plano. '
           'No cambies el escenario ni repitas siempre un árbol. Adornos elegantes con presencia clara, sin saturar la composición. '
           'Renos, Santa, trineos y muñecos son objetos decorativos, nunca personas reales ni personajes gigantes. '
           'No añadas nieve al paisaje tropical ni ambientes invernales irreales. Mantén iluminación de mañana, fotografía realista y colores naturales. '
           'No añadas letras ni firma: la firma original se incorpora desde su archivo habitual.')
 }

def valid_body(body, seasonal):
 if not seasonal:
  return True
 text=body.casefold()
 return (any(word in text for word in ('diciembre','navidad','navideñ'))
         and any(emoji in body for emoji in ('🎄','🎁','🎅','🦌','🔔')))
