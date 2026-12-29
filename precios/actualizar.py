"""Actualiza precios.js con los precios públicos de Jumbo, Merca Jumbo e Iberia.
Uso:  python3 actualizar.py precios.js        (lee fuentes.json, que está a su lado)
fuentes.json dice qué artículo corresponde a cada producto: la dirección en Jumbo y Merca Jumbo
('/2' al final = el paquete trae 2 libras) y el número de producto en Iberia.
Si una tienda no contesta, se conserva el precio anterior y se avisa.
Si un artículo ya no está en la web, su precio se borra a la cuarta lectura seguida sin encontrarlo.
Tarda unos 3 minutos: va despacio a propósito. No lo corras más de una vez al día.
Un cambio de más del 60% puede ser un error de la tienda: se aplica si la lectura siguiente lo confirma
(--todo lo aplica ya). Lo que está en espera queda anotado en pendientes.json.
Termina con error si de alguna tienda se leyó menos de la mitad."""
import re,html,json,sys,os,time,datetime,urllib.request,urllib.error,http.cookiejar
from concurrent.futures import ThreadPoolExecutor
UA='Mozilla/5.0 (compatible; lista-compra/1.0)'
WEB={'jumbo':'https://jumbo.com.do/','merca':'https://mercajumbo.com.do/'}
def abre(op,u):
    for k in range(3):
        try:
            with op.open(u,timeout=30) as r:return r.url,r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            if e.code==404:return u,''
            err=e
            if e.code==429:
                if k:break
                try:time.sleep(min(90,int(e.headers.get('Retry-After') or 45)))
                except ValueError:time.sleep(45)
        except Exception as e:err=e
        time.sleep(1+k)
    raise err
def magento(t,arts):
    op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()));op.addheaders=[('User-Agent',UA)]
    abre(op,WEB[t])  # deja la sesión lista
    def uno(a):
        i,s=a;s,_,d=s.partition('/')
        try:u,h=abre(op,WEB[t]+s)
        except Exception as e:return i,None,'no contestó: %s'%e
        # Un artículo retirado puede llevar a su categoría: ese precio sería de otra cosa.
        if not h or u.rstrip('/')!=WEB[t]+s:return i,None,'ya no está en la web'
        p=re.search(r'data-price-amount="([\d.]+)" data-price-type="finalPrice"',h)
        if not p:return i,None,'sin precio'
        return i,round(float(p[1])/int(d or 1),2),''
    # De uno en uno y con pausa: más rápido, la tienda responde 429 (demasiadas consultas).
    out=[];frena=0
    for a in arts:
        if frena>1:out.append((a[0],None,'sin leer: la tienda pidió bajar el ritmo'));continue
        r=uno(a);out.append(r);frena=frena+1 if '429' in r[2] else 0;time.sleep(.6)
    return out
def iberia(t,arts):
    u='https://hipermercadosiberia.com/wp-json/wc/store/v1/products?per_page=100&include='+','.join(str(n) for _,n in arts)
    op=urllib.request.build_opener();op.addheaders=[('User-Agent',UA)]
    q={p['id']:p for p in json.loads(abre(op,u)[1])}
    return [(i,int(q[n]['prices']['price'])/100,'' if q[n]['is_in_stock'] else 'agotado en la web') if n in q else (i,None,'ya no está en la web') for i,n in arts]
def lee_js(f):
    s=open(f,encoding='utf-8').read();return s[:s.index('window.PRECIOS')],json.loads(re.search(r'productos:(\[.*\])\s*\}',s,re.S)[1])
def main():
    f=sys.argv[1];F=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fuentes.json'),encoding='utf-8'))
    cab,P=lee_js(f);R={}
    fp=os.path.join(os.path.dirname(os.path.abspath(__file__)),'pendientes.json')
    pe=json.load(open(fp,encoding='utf-8')) if os.path.exists(fp) else {};nu={}
    def tienda(t):
        arts=[(i,v[t]) for i,v in F.items() if t in v]
        try:return t,(iberia if t=='iberia' else magento)(t,arts)
        except Exception as e:return t,[(i,None,'no contestó: %s'%e) for i,_ in arts]
    with ThreadPoolExecutor(3) as ex:
        for t,l in ex.map(tienda,['jumbo','merca','iberia']):R[t]=l
    por={p['id']:p for p in P};cam=[];av=[];ok={}
    for t,l in R.items():
        ok[t]=sum(v is not None for _,v,_ in l)
        for i,v,m in l:
            p=por[i]['p'];a=p.get(t)
            k=t+'/'+i;an=pe.get(k,{})
            if v is None:
                n=an.get('faltas',0)+(m=='ya no está en la web')
                if n>=4 and a:p.pop(t);cam.append(f'{t:7}{i}: {a} -> sin precio ({m})')
                else:av.append(f'{t:7}{i}: {m}; se queda en {a}')
                if a and n and n<4:nu[k]={'faltas':n}
            elif a and abs(v/a-1)>.6 and '--todo' not in sys.argv and not(an.get('precio') and abs(v/an['precio']-1)<.1):
                av.append(f'{t:7}{i}: pasa de {a} a {v}, falta confirmarlo');nu[k]={'precio':v}
            elif v!=a:cam.append(f'{t:7}{i}: {a} -> {v}');p[t]=v
            elif m:av.append(f'{t:7}{i}: {m}, precio {v}')
    # La fecha cambia solo en las tiendas de las que se leyó más de la mitad.
    hoy=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=4)).date().isoformat()
    s=open(f,encoding='utf-8').read();fe=json.loads((re.search(r'fechas:(\{[^}]*\})',s) or [0,'{}'])[1])
    for t,l in R.items():
        if ok[t]*2>len(l):fe[t]=hoy
    vj=max(fe.values()) if fe else hoy
    orden={k:n for n,k in enumerate(['jumbo','merca','iberia'])}
    for p in P:
        for c in('p','m'):p[c]=dict(sorted(p[c].items(),key=lambda x:orden.get(x[0],9)))
    with open(f,'w',encoding='utf-8') as o:
        o.write(cab+'window.PRECIOS={\n fecha:"%s",\n fechas:%s,\n productos:[\n  '%(vj,json.dumps(fe))+',\n  '.join(json.dumps(p,ensure_ascii=False) for p in P)+'\n ]\n};\n')
    with open(fp,'w',encoding='utf-8') as o:json.dump(nu,o,indent=1,sort_keys=True);o.write('\n')
    print('Leídos:',', '.join(f'{t} {ok[t]} de {len(l)}' for t,l in R.items()));print(f'\nCambios ({len(cam)}):');print('\n'.join(cam));print(f'\nAvisos ({len(av)}):');print('\n'.join(av))
    mal=[t for t,l in R.items() if ok[t]*2<=len(l)]
    if mal:sys.exit('No se pudo leer bien: '+', '.join(mal))
if __name__=='__main__':main()
