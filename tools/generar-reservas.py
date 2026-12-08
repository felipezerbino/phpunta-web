#!/usr/bin/env python3
"""Arma la CENTRAL DE RESERVAS en español, portugués e inglés, con el SEO de cada propiedad, sin intervención manual.

Corre en cada deploy y una vez por día (workflow deploy.yml): una propiedad que se publica en el panel aparece sola,
en los tres idiomas, con su título, descripción, imagen, datos estructurados (JSON-LD), hreflang y entrada en el sitemap.

Plantillas (no se publican: empiezan con _):
  reservas/_lista.html   buscador + lista + mapa
  reservas/_ficha.html   página de una propiedad
Textos de la interfaz en PT/EN: tools/i18n_reservas.py (PARES + traducir()).
Datos: backend /web/seo?lang=xx (una llamada por idioma; textos de las propiedades traducidos y cacheados en el servidor).

Salida (no versionada, ver .gitignore):
  {ES}/index.html, pt/reservas/index.html, en/reservas/index.html
  {ES}/<slug>/index.html, pt/reservas/<slug>/index.html, en/reservas/<slug>/index.html
  sitemap-reservas.xml (solo con la central publicada)
  y, con la central en /reservas, redirecciones en reservasnueva/ para los links viejos.
{ES} = carpeta en español: 'reservas' (publicada) o 'reservasnueva' (oculta). La elige RESERVAS_ES_DIR.

Uso: python3 tools/generar-reservas.py [URL_DEL_BACKEND] [archivo_lista_salida]
Si el backend no responde, genera solo las páginas de lista (sin fichas nuevas) y termina bien."""
import hashlib, html, json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n_reservas as I18N

API = (sys.argv[1] if len(sys.argv) > 1 else 'https://phpunta-backend-production.up.railway.app').rstrip('/')
SALIDA = sys.argv[2] if len(sys.argv) > 2 else None
RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SITIO = 'https://phpunta.uy'
ES_DIR = os.environ.get('RESERVAS_ES_DIR', 'reservasnueva').strip('/') or 'reservasnueva'
PUBLICADA = ES_DIR == 'reservas'   # oculta = noindex, sin sitemap ni links desde el sitio
LANGS = ['es', 'pt', 'en']
DIRS = {'es': ES_DIR, 'pt': 'pt/reservas', 'en': 'en/reservas'}
OG_LOCALE = {'es': 'es_UY', 'pt': 'pt_BR', 'en': 'en_US'}
HREFLANG = {'es': ['es', 'es-uy'], 'pt': ['pt', 'pt-br'], 'en': ['en', 'en-us']}
IMG_DEF = SITIO + '/assets/img/home-hero-loop.jpg'
IMG_LISTA = SITIO + '/assets/img/og-reservas-2.jpg'   # vista previa de la lista y de las selecciones (?sel=): el logo, no la foto de una propiedad

TX = {
  'es': {
    'lista_tit': 'Alquiler de casas y apartamentos en Punta del Este | Reservas Premium Host Punta',
    'lista_desc': 'Casas y apartamentos premium para alquilar en Punta del Este, La Barra, Manantiales, José Ignacio y Montevideo. Reservá directo con Premium Host Punta: disponibilidad y precio real al instante, sin comisiones de plataformas.',
    'lista_h1': 'Alquileres en Punta del Este',
    'tipo': {'casa': 'Casa', 'apartamento': 'Apartamento'},
    'en': 'en', 'dorm': ('dormitorio', 'dormitorios'), 'banos': ('baño', 'baños'), 'hues': 'hasta {n} huéspedes',
    'tit_sufijo': ' | Alquiler {lugar}',
    'cola': 'Reservá directo con Premium Host Punta: precio final y disponibilidad al instante.',
    'retirada_tit': 'Propiedad no disponible', 'retirada_desc': 'Esta propiedad ya no está disponible.',
    'inicio': 'Inicio', 'reservas': 'Reservas', 'comodidades': 'Comodidades', 'cargando': 'Cargando…',
    'ver': 'Ver propiedades',
  },
  'pt': {
    'lista_tit': 'Aluguel de casas e apartamentos em Punta del Este | Reservas Premium Host Punta',
    'lista_desc': 'Casas e apartamentos premium para alugar em Punta del Este, La Barra, Manantiales, José Ignacio e Montevidéu. Reserve direto com a Premium Host Punta: disponibilidade e preço real na hora, sem taxas de plataformas.',
    'lista_h1': 'Aluguéis em Punta del Este',
    'tipo': {'casa': 'Casa', 'apartamento': 'Apartamento'},
    'en': 'em', 'dorm': ('quarto', 'quartos'), 'banos': ('banheiro', 'banheiros'), 'hues': 'até {n} hóspedes',
    'tit_sufijo': ' | Aluguel {lugar}',
    'cola': 'Reserve direto com a Premium Host Punta: preço final e disponibilidade na hora.',
    'retirada_tit': 'Propriedade indisponível', 'retirada_desc': 'Esta propriedade não está mais disponível.',
    'inicio': 'Início', 'reservas': 'Reservas', 'comodidades': 'Comodidades', 'cargando': 'Carregando…',
    'ver': 'Ver propriedades',
  },
  'en': {
    'lista_tit': 'Punta del Este vacation rentals: houses and apartments | Premium Host Punta',
    'lista_desc': 'Premium houses and apartments for rent in Punta del Este, La Barra, Manantiales, José Ignacio and Montevideo. Book direct with Premium Host Punta: real availability and final price instantly, no platform fees.',
    'lista_h1': 'Vacation rentals in Punta del Este',
    'tipo': {'casa': 'House', 'apartamento': 'Apartment'},
    'en': 'in', 'dorm': ('bedroom', 'bedrooms'), 'banos': ('bathroom', 'bathrooms'), 'hues': 'up to {n} guests',
    'tit_sufijo': ' | Rental {lugar}',
    'cola': 'Book direct with Premium Host Punta: final price and availability instantly.',
    'retirada_tit': 'Property not available', 'retirada_desc': 'This property is no longer available.',
    'inicio': 'Home', 'reservas': 'Book', 'comodidades': 'Amenities', 'cargando': 'Loading…',
    'ver': 'See properties',
  },
}
INICIO = {'es': SITIO + '/', 'pt': SITIO + '/pt/', 'en': SITIO + '/en/'}

hechas = []
manifest = {}


def leer(path):
  req = urllib.request.Request(API + path, headers={'Accept': 'application/json', 'User-Agent': 'phpunta-web-deploy'})
  with urllib.request.urlopen(req, timeout=120) as r:
    return json.loads(r.read().decode('utf-8'))


def esc(s):
  return html.escape(str(s or ''), quote=True)


def url_lista(lang):
  return SITIO + '/' + DIRS[lang] + '/'


def url_ficha(lang, slug):
  return url_lista(lang) + slug + '/'


def escribir(rel, contenido):
  ruta = os.path.join(RAIZ, rel)
  os.makedirs(os.path.dirname(ruta), exist_ok=True)
  open(ruta, 'w', encoding='utf-8').write(contenido)
  hechas.append(rel)
  manifest[rel] = hashlib.sha1(contenido.encode('utf-8')).hexdigest()


def head_seo(lang, titulo, desc, url, imagen, alt_urls, tipo_og='website', jsonld=None):
  """Bloque de SEO para el <head> (reemplaza al marcador <!--SEO--> de la plantilla)."""
  h = []
  h.append('<title>' + esc(titulo) + '</title>')
  h.append('<meta name="description" content="' + esc(desc) + '" />')
  h.append('<meta name="robots" content="' + ('index, follow, max-image-preview:large, max-snippet:-1' if PUBLICADA else 'noindex, nofollow') + '" />')
  h.append('<link rel="canonical" href="' + esc(url) + '" />')
  for lg in LANGS:
    for code in HREFLANG[lg]:
      h.append('<link rel="alternate" hreflang="' + code + '" href="' + esc(alt_urls[lg]) + '" />')
  h.append('<link rel="alternate" hreflang="x-default" href="' + esc(alt_urls['es']) + '" />')
  for lg in LANGS:
    h.append('<meta name="php-alt-' + lg + '" content="' + esc(alt_urls[lg].replace(SITIO, '')) + '" />')
  h.append('<meta property="og:type" content="' + tipo_og + '" />')
  h.append('<meta property="og:site_name" content="Premium Host Punta" />')
  h.append('<meta property="og:locale" content="' + OG_LOCALE[lang] + '" />')
  for lg in LANGS:
    if lg != lang: h.append('<meta property="og:locale:alternate" content="' + OG_LOCALE[lg] + '" />')
  h.append('<meta property="og:title" content="' + esc(titulo) + '" />')
  h.append('<meta property="og:description" content="' + esc(desc) + '" />')
  h.append('<meta property="og:url" content="' + esc(url) + '" />')
  h.append('<meta property="og:image" content="' + esc(imagen) + '" />')
  h.append('<meta name="twitter:card" content="summary_large_image" />')
  h.append('<meta name="twitter:title" content="' + esc(titulo) + '" />')
  h.append('<meta name="twitter:description" content="' + esc(desc) + '" />')
  h.append('<meta name="twitter:image" content="' + esc(imagen) + '" />')
  for j in (jsonld or []):
    h.append('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace('</', '<\\/') + '</script>')
  return '\n'.join(h)


def armar(tpl, lang, base_path, seo, cuerpo_pre=None, slug='', estado='', edif_html=''):
  out = I18N.traducir(tpl, lang)
  out = re.sub(r'<html lang="[A-Za-z-]+"', '<html lang="' + {'es': 'es', 'pt': 'pt-BR', 'en': 'en'}[lang] + '"', out, count=1)
  # Links entre idiomas que dejan los pares de tools/i18n_reservas.py.
  for lg in LANGS:
    out = out.replace('__BASE_' + lg.upper() + '__', '/' + DIRS[lg] + '/')
  out = out.replace('<meta name="php-base" content="/reservasnueva/" />', '<meta name="php-base" content="' + base_path + '" />')
  # Lo que la plantilla trae de SEO (título, description, robots, og) lo reemplaza el bloque nuevo.
  a, b = out.find('<!--SEO-->'), out.find('<!--/SEO-->')
  if a < 0 or b < 0:
    raise SystemExit('La plantilla no tiene los marcadores <!--SEO--> … <!--/SEO-->')
  out = out[:a] + seo + out[b + len('<!--/SEO-->'):]
  out = out.replace('__SLUG__', esc(slug)).replace('__ESTADO__', esc(estado))
  if cuerpo_pre is not None:
    out = out.replace('<!--PRE-->', cuerpo_pre)
  out = out.replace('<!--EDIF-->', edif_html)
  # Las rutas fijas a la carpeta vieja que hayan quedado en la plantilla.
  out = out.replace('/reservasnueva/', base_path)
  return out


# Barrio tal como se nombra en cada idioma ("otra zona" no es un lugar: va "Punta del Este")
BARRIO_TX = {
  'pt': {'la Península': 'Península', 'Playa Brava': 'Praia Brava', 'Playa Mansa': 'Praia Mansa', 'Montevideo': 'Montevidéu'},
  'en': {'la Península': 'the Peninsula'},
}
LUGAR_TX = {'pt': {'Península': 'na Península'}, 'en': {}}


def barrio_de(lang, p):
  b = (p.get('barrio') or '').strip()
  if not b or b.lower() == 'otra zona': b = 'Punta del Este'
  if b.startswith('Roosevelt'): b = 'Roosevelt'
  return BARRIO_TX.get(lang, {}).get(b, b)


def en_barrio(lang, p):
  """'en la Península' / 'na Península' / 'in the Peninsula'."""
  b = barrio_de(lang, p)
  return LUGAR_TX.get(lang, {}).get(b) or (TX[lang]['en'] + ' ' + b)


# ── «El edificio» en cada ficha (pedido de Felipe, dic-2026): que Google nos encuentre al buscar por nombre de edificio
# ("alquiler Icon Brava", "Ocean Drive", "Tiburón Terrazas") sin páginas aparte por edificio.
# Nombre: tools/edificios.json (curado desde nombre_edificio de la Base) y, si el backend lo expone, el campo 'edificio'
# de /web/seo. Comodidades: solo las que la propiedad declara (amenities en español del backend). Nunca piso, unidad ni dirección.
try:
  EDIFICIOS = {k: v for k, v in json.load(open(os.path.join(RAIZ, 'tools', 'edificios.json'), encoding='utf-8')).items() if not k.startswith('_')}
except Exception as e:
  print('No se pudo leer tools/edificios.json (%s): las fichas salen sin la sección del edificio' % e)
  EDIFICIOS = {}

ED_TX = {
  'es': {'eye': {'edificio': 'El edificio', 'casa': 'La casa', 'casas': 'Las casas', 'chacra': 'La chacra', 'complejo': 'El complejo'},
         'pref': 'Edificio {n}',
         'intro': {'edificio': '{tipo} en el edificio {n}, {lugar}.', 'torre': '{tipo} en {n}, {lugar}.',
                   'casa': '{n}, {lugar}.', 'casas': '{n}, {lugar}.', 'chacra': '{n}, {lugar}.', 'complejo': '{tipo} en {n}, {lugar}.'},
         'com': 'Comodidades: {l}.', 'y': ' y ',
         'otras': {'edificio': 'Otras propiedades en este edificio', 'complejo': 'Otras propiedades en este complejo'},
         'desc': {'edificio': '{tipo} en el edificio {n}', 'torre': '{tipo} en {n}'},
         'f': {'piscina': 'piscina', 'gimnasio': 'gimnasio', 'sauna': 'sauna', 'jacuzzi': 'jacuzzi', 'personal': 'personal en el edificio',
               'ascensor': 'ascensor', 'estacionamiento': 'estacionamiento', 'parrillero': 'parrillero',
               'frente_mar': 'frente al mar', 'acceso_playa': 'acceso a la playa', 'cerca_playa': 'cerca de la playa'}},
  'pt': {'eye': {'edificio': 'O edifício', 'casa': 'A casa', 'casas': 'As casas', 'chacra': 'A chácara', 'complejo': 'O condomínio'},
         'pref': 'Edifício {n}',
         'intro': {'edificio': '{tipo} no edifício {n}, {lugar}.', 'torre': '{tipo} na {n}, {lugar}.',
                   'casa': '{n}, {lugar}.', 'casas': '{n}, {lugar}.', 'chacra': '{n}, {lugar}.', 'complejo': '{tipo} no {n}, {lugar}.'},
         'com': 'Comodidades: {l}.', 'y': ' e ',
         'otras': {'edificio': 'Outras propriedades neste edifício', 'complejo': 'Outras propriedades neste condomínio'},
         'desc': {'edificio': '{tipo} no edifício {n}', 'torre': '{tipo} na {n}'},
         'f': {'piscina': 'piscina', 'gimnasio': 'academia', 'sauna': 'sauna', 'jacuzzi': 'jacuzzi', 'personal': 'equipe no edifício',
               'ascensor': 'elevador', 'estacionamiento': 'estacionamento', 'parrillero': 'churrasqueira',
               'frente_mar': 'frente ao mar', 'acceso_playa': 'acesso à praia', 'cerca_playa': 'perto da praia'}},
  'en': {'eye': {'edificio': 'The building', 'casa': 'The house', 'casas': 'The houses', 'chacra': 'The country house', 'complejo': 'The complex'},
         'pref': '{n} building',
         'intro': {'edificio': '{tipo} in the {n} building, {lugar}.', 'torre': '{tipo} in {n}, {lugar}.',
                   'casa': '{n}, {lugar}.', 'casas': '{n}, {lugar}.', 'chacra': '{n}, {lugar}.', 'complejo': '{tipo} in {n}, {lugar}.'},
         'com': 'Amenities: {l}.', 'y': ' and ',
         'otras': {'edificio': 'Other properties in this building', 'complejo': 'Other properties in this complex'},
         'desc': {'edificio': '{tipo} in the {n} building', 'torre': '{tipo} in {n}'},
         'f': {'piscina': 'pool', 'gimnasio': 'gym', 'sauna': 'sauna', 'jacuzzi': 'hot tub', 'personal': 'building staff',
               'ascensor': 'elevator', 'estacionamiento': 'parking', 'parrillero': 'barbecue',
               'frente_mar': 'beachfront', 'acceso_playa': 'beach access', 'cerca_playa': 'near the beach'}},
}
# Comodidades reconocibles en las amenities (en español) que declara la propiedad. El orden es el de la frase.
ED_FEATS = [
  ('piscina', r'piscina|pileta'),
  ('gimnasio', r'gimnasio'),
  ('sauna', r'sauna'),
  ('jacuzzi', r'jacuzzi|^tina\b'),
  ('personal', r'personal del edificio|portero|porter[ií]a|recepci[oó]n|seguridad 24'),
  ('ascensor', r'ascensor'),
  ('estacionamiento', r'^estacionamiento(?!.*(calle|fuera de))|cochera|garaje'),
  ('parrillero', r'parrill(a|ero)(?!da)|barbacoa'),
]
SOLO_EDIFICIO = {'personal', 'ascensor'}   # en una casa no tienen sentido


def edificio_de(p):
  """{'nombre', 'tipo'} o None. Manda tools/edificios.json si tiene la propiedad (corrección manual; {"ocultar": true} la saca);
  si no, el campo 'edificio' de /web/seo (backend v2.858: nombre_edificio de la Base), así una propiedad nueva sale sola."""
  e = EDIFICIOS.get(p.get('slug') or '')
  if isinstance(e, dict) and e.get('ocultar'): return None   # corrección manual: esta propiedad sin sección
  if isinstance(e, dict) and str(e.get('nombre') or '').strip():
    return {'nombre': str(e['nombre']).strip()[:80], 'tipo': e.get('tipo') if e.get('tipo') in ED_TX['es']['eye'] else 'edificio'}
  raw = re.sub(r'\s*\([^)]*\)\s*$', '', str(p.get('edificio') or '')).strip()
  if not raw: return None
  m = re.match(r'(?i)edificio\s+(.+)', raw)
  if m: return {'nombre': m.group(1).strip()[:80], 'tipo': 'edificio'}
  if re.match(r'(?i)casas\s', raw): return {'nombre': raw[:80], 'tipo': 'casas'}
  if re.match(r'(?i)(casa|villa)\s', raw): return {'nombre': raw[:80], 'tipo': 'casa'}
  if re.match(r'(?i)chacra\s', raw): return {'nombre': raw[:80], 'tipo': 'chacra'}
  if re.match(r'(?i)apartamento\s', raw): return None   # "Apartamento X" no es el nombre de un edificio
  return {'nombre': raw[:80], 'tipo': 'casa' if p.get('tipo') == 'casa' else 'edificio'}


def _ed_es_torre(e):
  return e['tipo'] == 'edificio' and re.match(r'(?i)torre\s', e['nombre']) is not None


def ed_h2(lang, e):
  """Encabezado con el nombre tal como se busca: 'Edificio Icon Brava' / 'Edifício Icon Brava' / 'Icon Brava building'."""
  if e['tipo'] == 'edificio' and not _ed_es_torre(e):
    return ED_TX[lang]['pref'].format(n=e['nombre'])
  return e['nombre']


def ed_feats(p_es, e):
  am = [str(a).strip().lower() for a in ((p_es or {}).get('amenities') or []) if isinstance(a, str)]
  out = []
  for k, rx in ED_FEATS:
    if e['tipo'] != 'edificio' and k in SOLO_EDIFICIO: continue
    if any(re.search(rx, a) for a in am): out.append(k)
  if any(a.startswith('frente al mar') or 'frente a la playa' in a for a in am): out.append('frente_mar')
  elif any(re.search(r'acceso (compartido )?a la playa', a) for a in am): out.append('acceso_playa')
  elif any(a.startswith('cerca de la playa') for a in am): out.append('cerca_playa')
  return out


def ed_lista(lang, xs):
  if len(xs) <= 1: return ''.join(xs)
  return ', '.join(xs[:-1]) + ED_TX[lang]['y'] + xs[-1]


# Frases del anuncio (el resumen que sirve el backend en cada idioma) que hablan del EDIFICIO o del ENTORNO: comodidades del
# edificio, seguridad, distancias a la playa o a servicios. Se toman tal cual (ya traducidas por el backend), como mucho 2,
# y nunca las que hablan de la unidad (dormitorios, baños, piso), de una dirección, de códigos o del wifi.
ED_CUE_EDIF = {
  'es': r'^(el |este |un )?(edificio|complejo|barrio privado)\b.*\b(suma|cuenta|tiene|ofrece|incluye|con|dispone)\b|\bbarrio privado\b|\bseguridad 24',
  'pt': r'^(o |este |um )?(edif[ií]cio|pr[eé]dio|condom[ií]nio)\b.*\b(conta|tem|oferece|inclui|com|disp[õo]e|soma)\b|\bcondom[ií]nio fechado\b|\bseguran[çc]a 24',
  'en': r'^(the |this |a )?([\w\'-]+ ){0,3}(building|complex|tower|gated community)\b.*\b(offers|adds|has|features|includes|with|boasts)\b|\bgated community\b|\b24-hour security\b',
}
ED_CUE_DIST = {
  'es': r'\b\d+\s*(minutos?|cuadras?|metros|m)\b.*\b(a pie|de la playa|de la mansa|de la brava|playa|shopping|centro|gorlero|puerto)\b|\b(a pasos|frente) (de|a) la playa\b',
  'pt': r'\b\d+\s*(minutos?|quadras?|metros|m)\b.*\b(a p[ée]|da praia|praia|shopping|centro|porto)\b|\ba poucos passos da praia\b',
  'en': r'\b\d+[- ]?(minutes?|minute|blocks?|meters|metres|m)\b.*\b(walk|beach|shopping|downtown|port|from la)\b|\bsteps from the beach\b',
}
ED_NO = (r'dormitori|habitaci|suite|baño|banheir|quarto|bedroom|bathroom|hu[ée]sped|h[óo]spede|guest|personas|pessoas|people|'
         r'\bpiso\b|\bandar\b|\bfloor\b|planta baja|t[ée]rreo|ground-floor|unidad|unidade|\bunit\b|apartamento|departamento|apartment|'
         r'wi-?fi|c[óo]digo|code|clave|contrase|senha|password|llave|chave|\bkey\b|'
         r'\b(bvar|av|avda|avenida|calle|rua|street|ruta|rota|road|esquina|corner)\b|tenés|you\'ll find|voc[êe] encontra|'
         r'ideal para|perfect for|perfeito para|fiesta|festa|part(y|ies)|'
         r'[áa]tico|cobertura|penthouse|d[úu]plex|duplex|m²|\bm2\b|despert|acordar|wake up|desayun|caf[ée] da manh|breakfast|'
         r'\btu |\btus |\bseu |\bsua |\byour |balc[óo]n|varanda|balcony|terraza|terra[çc]o|terrace|jard[ií]n|jardim|garden|oasis|o[áa]sis')
ED_ABREV = r'\b(Bvar|Av|Avda|Dr|Sr|Sra|St|Pte|Gral|aprox|approx|Nº|No)\.'
# "mirador en el piso 24" es del edificio, pero el número de piso no va: se saca la mención antes de mirar la frase.
ED_PISO_RX = r',?\s*(en el piso \d+|no \d+[ºo°]? andar|on the \d+(st|nd|rd|th) floor)'


def ed_frases(lang, p, p_es):
  r = str(p.get('resumen') or '')
  if not r: return []
  if lang != 'es' and r.strip() == str((p_es or {}).get('resumen') or '').strip(): return []   # todavía sin traducir: nada en español
  r = re.split(r'🔹|\n', r)[0]
  r = re.sub(ED_ABREV, lambda m: m.group(0).replace('.', '․'), r)
  frases = re.split(r'(?<=[.!?])\s+', re.sub(r'\s+', ' ', r).strip())
  out, vistas = [], set()
  for f in frases:
    f = f.replace('․', '.').strip()
    if not re.search(r'[.!?]$', f) or len(f) < 25 or len(f) > 260: continue   # la última puede venir cortada
    f2 = re.sub(ED_PISO_RX, '', f, flags=re.I)
    if re.search(ED_NO, f2, re.I): continue
    edif = re.search(ED_CUE_EDIF[lang], f2, re.I)
    if not (edif or re.search(ED_CUE_DIST[lang], f2, re.I)): continue
    k = re.sub(r'\W', '', f2.lower())
    if k in vistas: continue
    vistas.add(k); out.append(('edif' if edif else 'dist', f2))
    if len(out) >= 2: break
  return out


def ed_parrafo(lang, p, p_es, e):
  E = ED_TX[lang]
  tipo = TX[lang]['tipo'].get(p.get('tipo') or 'apartamento', TX[lang]['tipo']['apartamento'])
  clave = 'torre' if _ed_es_torre(e) else e['tipo']
  t = E['intro'][clave].format(tipo=tipo, n=e['nombre'], lugar=en_barrio(lang, p))
  frases = ed_frases(lang, p, p_es)
  fs = [E['f'][k] for k in ed_feats(p_es, e)]
  # Si el anuncio ya cuenta qué tiene el edificio, esa frase reemplaza a la lista de comodidades (no se repite).
  if fs and not any(tp == 'edif' for tp, _ in frases): t += ' ' + E['com'].format(l=ed_lista(lang, fs))
  for _, f in frases: t += ' ' + f[0].upper() + f[1:]
  return t[0].upper() + t[1:]


def ed_seccion(lang, p, p_es, e, hermanas):
  """HTML de la sección (va igual en el contenido para buscadores y en la página que arma la app)."""
  E = ED_TX[lang]
  h = ('<div class="sec sec-edif" id="secEdif"><div class="eyebrow">' + esc(E['eye'][e['tipo']]) + '</div>'
       '<h2>' + esc(ed_h2(lang, e)) + '</h2><p class="desc">' + esc(ed_parrafo(lang, p, p_es, e)) + '</p>')
  if hermanas and e['tipo'] in E['otras']:
    h += ('<h3>' + esc(E['otras'][e['tipo']]) + '</h3><ul class="edif-otras">'
          + ''.join('<li><a href="/' + DIRS[lang] + '/' + esc(q['slug']) + '/">' + esc(q.get('titulo')) + '</a></li>' for q in hermanas[:8]) + '</ul>')
  return h + '</div>'


def ed_jsonld(e):
  """Dónde está la propiedad (schema.org containedInPlace) o, en una casa, su nombre propio."""
  if e['tipo'] == 'edificio':
    return {'containedInPlace': {'@type': 'ApartmentComplex', 'name': ed_h2('es', e) if not _ed_es_torre(e) else e['nombre']}}
  if e['tipo'] == 'complejo':
    return {'containedInPlace': {'@type': 'GatedResidenceCommunity', 'name': e['nombre']}}
  return {'alternateName': e['nombre']}


def descripcion(lang, p, e=None):
  t = TX[lang]
  tipo = t['tipo'].get(p.get('tipo') or 'apartamento', t['tipo']['apartamento'])
  if e and e['tipo'] in ('edificio',):
    partes = [ED_TX[lang]['desc']['torre' if _ed_es_torre(e) else 'edificio'].format(tipo=tipo, n=e['nombre']) + ', ' + en_barrio(lang, p)]
  else:
    partes = [tipo + ' ' + en_barrio(lang, p)]
  if p.get('dormitorios'): partes.append('%s %s' % (p['dormitorios'], t['dorm'][0 if p['dormitorios'] == 1 else 1]))
  if p.get('huespedes'): partes.append(t['hues'].format(n=p['huespedes']))
  base = ', '.join(partes) + '. '
  extra = re.sub(r'\s+', ' ', str(p.get('resumen') or '')).strip()
  d = base + (extra + ' ' if extra else '') + t['cola']
  if len(d) > 300:
    d = base + (extra[:300 - len(base) - len(t['cola']) - 3].rsplit(' ', 1)[0] + '… ' if extra else '') + t['cola']
  return d[:320]


def jsonld_ficha(lang, p, url, desc, e=None):
  fotos = [f for f in (p.get('fotos') or []) if isinstance(f, str) and f.startswith('https://')][:8]
  ld = {'@context': 'https://schema.org', '@type': 'VacationRental', 'name': p.get('titulo'), 'url': url, 'description': desc,
        'inLanguage': lang, 'identifier': p.get('slug'),
        'brand': {'@type': 'Organization', 'name': 'Premium Host Punta', 'url': SITIO + '/'},
        'address': {'@type': 'PostalAddress', 'addressLocality': barrio_de(lang, p), 'addressRegion': 'Maldonado', 'addressCountry': 'UY'}}
  if fotos: ld['image'] = fotos
  c = p.get('coord') or {}
  if isinstance(c.get('lat'), (int, float)) and isinstance(c.get('lng'), (int, float)):
    ld['latitude'] = round(c['lat'], 3); ld['longitude'] = round(c['lng'], 3)
  acc = {'@type': 'Accommodation', 'additionalType': 'House' if p.get('tipo') == 'casa' else 'Apartment'}
  if p.get('huespedes'): acc['occupancy'] = {'@type': 'QuantitativeValue', 'maxValue': p['huespedes']}
  if p.get('dormitorios'): acc['numberOfBedrooms'] = p['dormitorios']
  if p.get('banos'): acc['numberOfBathroomsTotal'] = p['banos']
  am = [a for a in (p.get('amenities') or []) if isinstance(a, str)][:25]
  if am: acc['amenityFeature'] = [{'@type': 'LocationFeatureSpecification', 'name': a, 'value': True} for a in am]
  ld['containsPlace'] = acc
  if e: ld.update(ed_jsonld(e))
  if p.get('checkin'): ld['checkinTime'] = p['checkin']
  if p.get('checkout'): ld['checkoutTime'] = p['checkout']
  bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
    {'@type': 'ListItem', 'position': 1, 'name': TX[lang]['inicio'], 'item': INICIO[lang]},
    {'@type': 'ListItem', 'position': 2, 'name': TX[lang]['reservas'], 'item': url_lista(lang)},
    {'@type': 'ListItem', 'position': 3, 'name': p.get('titulo'), 'item': url}]}
  return [ld, bc]


def pre_ficha(lang, p, desc, edif=''):
  """Contenido visible para buscadores dentro de la página (la app lo reemplaza al cargar)."""
  t = TX[lang]
  am = [a for a in (p.get('amenities') or []) if isinstance(a, str)][:20]
  foto = (p.get('fotos') or [None])[0]
  return ('<div class="seo-pre"><h1 style="font-weight:300">' + esc(p.get('titulo')) + '</h1>'
          + ('<img src="' + esc(foto) + '" alt="' + esc(p.get('titulo')) + '" width="600" style="max-width:100%;height:auto;margin:14px 0" />' if foto else '')
          + '<p style="margin-top:10px">' + esc(desc) + '</p>'
          + ('<h2 style="font-size:1.2rem;margin-top:14px">' + t['comodidades'] + '</h2><ul>' + ''.join('<li>' + esc(a) + '</li>' for a in am) + '</ul>' if am else '')
          + edif
          + '<p style="margin-top:10px">' + t['cargando'] + '</p></div>')


def pre_lista(lang, props):
  t = TX[lang]
  items = ''.join('<li><a href="' + esc(url_ficha(lang, p['slug'])) + '">' + esc(p.get('titulo')) + '</a> — ' + esc(t['tipo'].get(p.get('tipo') or 'apartamento', '')) + ', ' + esc(barrio_de(lang, p)) + '</li>' for p in props)
  return '<div class="seo-pre" id="seoPre"><h1 style="font-weight:300;font-size:1.6rem">' + esc(t['lista_h1']) + '</h1><ul>' + items + '</ul></div>'


def main():
  tpl_lista = open(os.path.join(RAIZ, 'reservas', '_lista.html'), encoding='utf-8').read()
  tpl_ficha = open(os.path.join(RAIZ, 'reservas', '_ficha.html'), encoding='utf-8').read()
  datos = {}
  for lang in LANGS:
    try:
      d = leer('/web/seo?lang=' + lang)
      if d.get('ok'): datos[lang] = d
    except Exception as e:
      print('No se pudo leer /web/seo?lang=%s (%s)' % (lang, e))
  props_es = (datos.get('es') or {}).get('publicadas') or []
  sitemap = []
  hoy = __import__('datetime').date.today().isoformat()
  for lang in LANGS:
    t = TX[lang]
    d = datos.get(lang) or datos.get('es') or {}
    props = d.get('publicadas') or []
    base_path = '/' + DIRS[lang] + '/'
    alt = {lg: url_lista(lg) for lg in LANGS}
    ld_lista = [{'@context': 'https://schema.org', '@type': 'ItemList', 'name': t['lista_h1'], 'url': url_lista(lang),
                 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': url_ficha(lang, p['slug']), 'name': p.get('titulo')} for i, p in enumerate(props)]}]
    seo = head_seo(lang, t['lista_tit'], t['lista_desc'], url_lista(lang), IMG_LISTA, alt, 'website', ld_lista)
    html_lista = armar(tpl_lista, lang, base_path, seo, pre_lista(lang, props))
    escribir(DIRS[lang] + '/index.html', html_lista)
    # En el hosting, el .htaccess de la raíz sirve /reservas/ desde reservas.html (regla vieja de la central de Avantio).
    # Se publica ahí la misma lista (todas sus rutas son absolutas y el canonical es /reservas/), así no hay que tocar el .htaccess.
    if PUBLICADA and lang == 'es':
      escribir('reservas.html', html_lista)
    sitemap.append((url_lista(lang), alt, 'daily', '0.9'))
    es_por_slug = {q.get('slug'): q for q in props_es}
    ed_por_slug = {q.get('slug'): edificio_de(es_por_slug.get(q.get('slug')) or q) for q in props}
    for p in props:
      slug = p.get('slug') or ''
      if not re.fullmatch(r'[a-z0-9-]{1,60}', slug): continue
      url = url_ficha(lang, slug)
      e = ed_por_slug.get(slug)
      edif = ''
      if e:
        clave = (e['tipo'], re.sub(r'[^a-z0-9]', '', e['nombre'].lower()))
        hermanas = [q for q in props if q is not p and re.fullmatch(r'[a-z0-9-]{1,60}', q.get('slug') or '') and ed_por_slug.get(q.get('slug'))
                    and (ed_por_slug[q['slug']]['tipo'], re.sub(r'[^a-z0-9]', '', ed_por_slug[q['slug']]['nombre'].lower())) == clave]
        edif = ed_seccion(lang, p, es_por_slug.get(slug) or p, e, hermanas)
      desc = descripcion(lang, p, e)
      titulo = (p.get('titulo') or 'Premium Host Punta') + t['tit_sufijo'].format(lugar=en_barrio(lang, p))
      alt = {lg: url_ficha(lg, slug) for lg in LANGS}
      seo = head_seo(lang, titulo, desc, url, (p.get('fotos') or [IMG_DEF])[0], alt, 'website', jsonld_ficha(lang, p, url, desc, e))
      escribir(DIRS[lang] + '/' + slug + '/index.html', armar(tpl_ficha, lang, base_path, seo, pre_ficha(lang, p, desc, edif), slug, 'publicada', edif))
      sitemap.append((url, alt, 'weekly', '0.8', (p.get('fotos') or [])[:5], p.get('titulo')))
    for slug in (d.get('retiradas') or []):
      if not re.fullmatch(r'[a-z0-9-]{1,60}', slug or ''): continue
      url = url_ficha(lang, slug)
      alt = {lg: url_ficha(lg, slug) for lg in LANGS}
      seo = head_seo(lang, t['retirada_tit'], t['retirada_desc'], url, IMG_DEF, alt).replace('index, follow, max-image-preview:large, max-snippet:-1', 'noindex, follow')
      escribir(DIRS[lang] + '/' + slug + '/index.html', armar(tpl_ficha, lang, base_path, seo, '', slug, 'retirada'))
  # Con la central publicada: los links viejos de /reservasnueva/ llevan a /reservas/ (con fechas, selección, etc.).
  if PUBLICADA:
    def redir(destino):
      return ('<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8" /><meta name="robots" content="noindex, follow" />'
              '<link rel="canonical" href="' + SITIO + destino + '" /><meta http-equiv="refresh" content="0; url=' + destino + '" />'
              '<script>location.replace(' + json.dumps(destino) + ' + location.search + location.hash);</script>'
              '<title>Reservas · Premium Host Punta</title></head><body><a href="' + destino + '">Reservas</a></body></html>')
    escribir('reservasnueva/index.html', redir('/reservas/'))
    for p in props_es:
      if re.fullmatch(r'[a-z0-9-]{1,60}', p.get('slug') or ''):
        escribir('reservasnueva/' + p['slug'] + '/index.html', redir('/reservas/' + p['slug'] + '/'))
    xs = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for it in sitemap:
      loc, alt, freq, pri = it[0], it[1], it[2], it[3]
      xs.append('  <url><loc>' + esc(loc) + '</loc><lastmod>' + hoy + '</lastmod><changefreq>' + freq + '</changefreq><priority>' + pri + '</priority>')
      for lg in LANGS:
        for code in HREFLANG[lg]:
          xs.append('    <xhtml:link rel="alternate" hreflang="' + code + '" href="' + esc(alt[lg]) + '"/>')
      xs.append('    <xhtml:link rel="alternate" hreflang="x-default" href="' + esc(alt['es']) + '"/>')
      if len(it) > 4:
        for f in it[4]:
          xs.append('    <image:image><image:loc>' + esc(f) + '</image:loc><image:title>' + esc(it[5]) + '</image:title></image:image>')
      xs.append('  </url>')
    xs.append('</urlset>')
    escribir('sitemap-reservas.xml', '\n'.join(xs) + '\n')
  # Lo que se generó, con su huella: el deploy sube solo lo que cambió respecto de lo publicado.
  escribir('reservas-manifest.json', json.dumps(manifest, sort_keys=True))
  print('Páginas generadas: %d (español en /%s/%s)' % (len(hechas), ES_DIR, '' if PUBLICADA else ', oculta'))
  if SALIDA:
    open(SALIDA, 'w').write('\n'.join(hechas) + '\n')


main()
