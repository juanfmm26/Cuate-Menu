"""Lee la tasa oficial del dólar en bcv.org.ve y la guarda en tasa.json.
Si el BCV no responde, usa el promedio oficial de ve.dolarapi.com como respaldo.
Guarda la tasa nueva y la anterior: el menú usa la que ya está vigente según la fecha valor."""
import json, re, ssl, urllib.request, datetime, pathlib
P = pathlib.Path(__file__).resolve().parent.parent / 'tasa.json'
UA = {'User-Agent': 'Mozilla/5.0 (menu Cuate)'}

def get(url, insecure=False):
    ctx = ssl._create_unverified_context() if insecure else None  # el certificado del BCV suele venir incompleto
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40, context=ctx) as r:
        return r.read().decode('utf-8', 'replace')

def bcv():
    h = get('https://www.bcv.org.ve/glosario/cambio-oficial', insecure=True)
    m = re.search(r'id="dolar".*?<strong>\s*([\d.,]+)\s*</strong>', h, re.S)
    f = re.search(r'date-display-single[^>]*content="(\d{4}-\d{2}-\d{2})', h)
    usd = float(m.group(1).replace('.', '').replace(',', '.'))
    return {'usd': round(usd, 4), 'fecha': f.group(1), 'fuente': 'BCV'}

def respaldo():
    j = json.loads(get('https://ve.dolarapi.com/v1/dolares/oficial'))
    return {'usd': round(float(j['promedio']), 4), 'fecha': j['fechaActualizacion'][:10], 'fuente': 'BCV vía DolarApi'}

try:
    n = bcv()
except Exception as e:
    print('BCV no respondió:', e)
    n = respaldo()
assert 50 < n['usd'] < 1_000_000, n
old = json.loads(P.read_text()) if P.exists() else {}
if old.get('fecha') == n['fecha'] and old.get('usd') == n['usd']:
    print('sin cambios', n); raise SystemExit
out = dict(n)
if old.get('fecha') and old.get('fecha') != n['fecha']:
    out['anterior'] = {'usd': old['usd'], 'fecha': old['fecha']}
elif old.get('anterior'):
    out['anterior'] = old['anterior']
out['leido'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
P.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print('actualizada', out)
