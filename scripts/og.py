"""Imágenes para compartir (WhatsApp, Instagram, X): 1200 x 630.

- public/og.png: la general del sitio (está en el repo; se regenera si hay Pillow).
- public/og/<id>.png: una por función, con título, día, hora y sede; si la función
  tiene foto, va del lado derecho con el corte en diagonal del sitio.
Si falta Pillow o falla algo, no frena la publicación: las páginas usan og.png.
"""
import io, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
FONTS = os.path.join(ROOT, 'scripts', 'fonts')
W, H = 1200, 630
BG, INK, MUTE, ACC = (22, 22, 22), (245, 241, 232), (190, 184, 172), (229, 87, 63)
DN = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MN = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
ENT = {'libre': 'Entrada libre', 'reserva': 'Con reserva', 'retiro': 'Retirar entrada', 'gorra': 'A la gorra'}

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except Exception:  # noqa: BLE001
    Image = None


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def wrap(d, text, f, width, maxlines):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > maxlines:
        lines = lines[:maxlines]
        while d.textlength(lines[-1] + '…', font=f) > width and ' ' in lines[-1]:
            lines[-1] = lines[-1].rsplit(' ', 1)[0]
        lines[-1] += '…'
    return lines


def base():
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im, 'RGBA')
    d.polygon([(60, H // 2), (W, -40), (W, H + 40)], fill=(255, 255, 255, 14))
    d.line([(60, H // 2 - 6), (W, -46)], fill=(245, 241, 232, 110), width=2)
    d.line([(60, H // 2 + 6), (W, H + 46)], fill=(245, 241, 232, 110), width=2)
    d.ellipse([42, H // 2 - 18, 78, H // 2 + 18], fill=ACC)
    return im, d


def marca(d, x, y, size=40):
    fi, fr = font('CrimsonText-Italic.ttf', size), font('CrimsonText-Regular.ttf', size)
    d.text((x, y), 'cine', font=fi, fill=INK)
    d.text((x + d.textlength('cine ', font=fi), y), 'gratis', font=fr, fill=INK)


def foto_derecha(im, url):
    if not url or not url.startswith('https://'):
        return False
    try:
        req = urllib.request.Request(url.replace('/w300/', '/w780/'), headers={'User-Agent': 'cinegratis-build'})
        with urllib.request.urlopen(req, timeout=10) as r:
            ph = Image.open(io.BytesIO(r.read())).convert('RGB')
    except Exception:  # noqa: BLE001
        return False
    x0 = 560
    w, h = W - x0, H
    sc = max(w / ph.width, h / ph.height)
    ph = ph.resize((int(ph.width * sc) + 1, int(ph.height * sc) + 1))
    ph = ph.crop(((ph.width - w) // 2, (ph.height - h) // 2, (ph.width - w) // 2 + w, (ph.height - h) // 2 + h))
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).polygon([(0, h // 2), (w, 0), (w, h)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1))
    shade = Image.new('RGB', (w, h), BG)
    ph = Image.blend(ph, shade, 0.18)
    im.paste(ph, (x0, 0), mask)
    return True


def general(path):
    im, d = base()
    marca(d, 110, 150, 120)
    f = font('CrimsonText-Italic.ttf', 46)
    d.text((114, 320), 'Todo el cine gratis de Buenos Aires', font=f, fill=INK)
    d.text((114, 374), 'y el conurbano, día por día.', font=f, fill=INK)
    d.text((114, 520), 'cinegratis.com.ar', font=font('Inter-Medium.otf', 30), fill=MUTE)
    im.save(path, optimize=True)


def funcion(f, s, path):
    import datetime
    im, d = base()
    con_foto = foto_derecha(im, f.get('foto'))
    ancho = 560 if con_foto else 1000
    marca(d, 110, 52, 40)
    fe = datetime.date.fromisoformat(f['fecha'])
    cuando = '%s %d de %s' % (DN[fe.weekday()], fe.day, MN[fe.month - 1]) + (' · %s' % f['hora'] if f.get('hora') else '')
    d.text((112, 140), cuando.upper(), font=font('Inter-Medium.otf', 26), fill=ACC)
    size = 78
    while size > 44:
        ft = font('CrimsonText-Regular.ttf', size)
        lines = wrap(d, f['titulo'], ft, ancho - 112, 3)
        if not lines[-1].endswith('…') or size <= 46:
            break
        size -= 6
    y = 190
    for ln in lines:
        d.text((108, y), ln, font=ft, fill=INK)
        y += int(size * 1.05)
    sub = ' · '.join(x for x in [f.get('director'), f.get('ciclo')] if x)
    if sub:
        for ln in wrap(d, sub, font('CrimsonText-Italic.ttf', 30), ancho - 112, 1):
            d.text((112, y + 16), ln, font=font('CrimsonText-Italic.ttf', 30), fill=MUTE)
        y += 46
    fi = font('Inter-Regular.otf', 28)
    lugar = s.get('n', '') + (' · ' + s['b'] if s.get('b') else '')
    for ln in wrap(d, lugar, fi, ancho - 112, 2):
        d.text((112, 492 if len(lugar) < 40 else 470), ln, font=fi, fill=INK)
    ent = ENT.get(f.get('entrada'), '')
    fb = font('Inter-Medium.otf', 24)
    tw = d.textlength(ent, font=fb)
    bg, fg = {'libre': ((227, 239, 227), (36, 80, 46)), 'gorra': ((247, 236, 210), (107, 75, 11))}.get(f.get('entrada'), ((226, 234, 246), (29, 63, 115)))
    d.rounded_rectangle([110, 548, 110 + tw + 28, 590], radius=6, fill=bg)
    d.text((124, 554), ent, font=fb, fill=fg)
    im.save(path, optimize=True)


def generar(F, S):
    """Devuelve cuántas imágenes hizo, o None si no hay Pillow."""
    if Image is None:
        print('Imágenes para compartir: sin Pillow, se usa og.png para todo')
        return None
    os.makedirs(os.path.join(PUB, 'og'), exist_ok=True)
    try:
        general(os.path.join(PUB, 'og.png'))
    except Exception as x:  # noqa: BLE001
        print('No se pudo rehacer og.png:', x)
    n = 0
    for f in F:
        try:
            funcion(f, S.get(f['sede'], {}), os.path.join(PUB, 'og', f['id'] + '.png'))
            n += 1
        except Exception as x:  # noqa: BLE001
            print('Imagen de', f.get('id'), 'falló:', x)
    print('Imágenes para compartir:', n)
    return n
