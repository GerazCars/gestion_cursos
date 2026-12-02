import json
from pathlib import Path
from datetime import datetime
from html import escape

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'coverage.json'
OUTPUT = BASE / 'reporte_testing.html'
# Actualiza estos valores si vuelves a ejecutar una cantidad distinta de pruebas.
TESTS_TOTAL, TESTS_PASSED, TESTS_FAILED = 28, 28, 0
EXCLUDE = ('/tests.py', '/migrations/', '/management/', '__pycache__')

if not SOURCE.exists():
    raise SystemExit('No existe coverage.json. Ejecuta primero: coverage json -o coverage.json')

data = json.loads(SOURCE.read_text(encoding='utf-8'))
files = []
for name, info in data.get('files', {}).items():
    normalized = '/' + name.replace('\\', '/').lstrip('/')
    if any(part in normalized for part in EXCLUDE):
        continue
    summary = info.get('summary', {})
    statements = int(summary.get('num_statements', 0))
    if not statements:
        continue
    missing = int(summary.get('missing_lines', 0))
    files.append({'name': name.replace('\\', '/'), 'statements': statements,
                  'covered': statements - missing, 'missing': missing,
                  'percent': round(float(summary.get('percent_covered', 0)), 1),
                  'lines': info.get('missing_lines', [])})

files.sort(key=lambda item: item['percent'])
statements = sum(item['statements'] for item in files)
missing = sum(item['missing'] for item in files)
covered = statements - missing
coverage = round(covered * 100 / statements, 1) if statements else 0
high = sum(item['percent'] >= 85 for item in files)
medium = sum(60 <= item['percent'] < 85 for item in files)
low = sum(item['percent'] < 60 for item in files)
pass_rate = round(TESTS_PASSED * 100 / TESTS_TOTAL) if TESTS_TOTAL else 0

def level(value):
    if value >= 85:
        return 'high', 'Alta'
    if value >= 60:
        return 'medium', 'Media'
    return 'low', 'Baja'

rows = []
for item in files:
    css, label = level(item['percent'])
    lines = ', '.join(str(number) for number in item['lines'][:15])
    if len(item['lines']) > 15:
        lines += ', …'
    cells = [
        f"<td class='filename'>{escape(item['name'])}</td>",
        f"<td>{item['statements']}</td>", f"<td>{item['covered']}</td>",
        f"<td>{item['missing']}</td>",
        f"<td><div class='meter'><i class='{css}' style='width:{item['percent']}%'></i></div><b>{item['percent']}%</b></td>",
        f"<td><span class='tag {css}'>{label}</span></td>",
        f"<td class='lines'>{escape(lines) or '—'}</td>"
    ]
    rows.append(f"<tr data-name='{escape(item['name'].lower())}' data-level='{css}'>" + ''.join(cells) + '</tr>')

bars = []
for item in sorted(files, key=lambda value: value['percent'], reverse=True)[:10]:
    css, _ = level(item['percent'])
    short_name = item['name'].replace('core/', '')
    bars.append(f"<div class='barrow'><span title='{escape(item['name'])}'>{escape(short_name)}</span><div class='bar'><i class='{css}' style='width:{item['percent']}%'></i></div><b>{item['percent']}%</b></div>")

stamp = datetime.now().strftime('%d/%m/%Y %H:%M')
page = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dashboard Testing | Gestión de Cursos</title><style>
:root{--bg:#0b1120;--panel:#141f33;--line:#293a55;--txt:#eef4ff;--muted:#9aabc4;--green:#39c99a;--yellow:#efbd5b;--red:#ef777e;--blue:#82aaff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 10% 0,#1c3152,transparent 32%),var(--bg);color:var(--txt);font:14px Segoe UI,Arial,sans-serif}
main{max-width:1400px;margin:auto;padding:32px 24px 48px}header{display:flex;justify-content:space-between;gap:18px;margin-bottom:25px}
.kicker{color:var(--blue);font-size:11px;letter-spacing:2px;font-weight:800;text-transform:uppercase}h1{font-size:30px;margin:7px 0}p{color:var(--muted);margin:0}
.date,.card,.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px}.date{padding:11px 14px;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:16px}.card{padding:19px}.label{font-size:11px;color:var(--muted);font-weight:700;text-transform:uppercase;letter-spacing:1px}
.value{font-size:34px;font-weight:800;margin:8px 0 1px}.green-text{color:var(--green)}.blue-text{color:var(--blue)}.red-text{color:var(--red)}.note{font-size:12px;color:var(--muted)}
.twocol{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}.panel{padding:21px;margin-bottom:16px}h2{font-size:16px;margin:0 0 4px}.sub{font-size:12px;margin-bottom:19px}
.summary{display:flex;gap:24px;align-items:center}.donut{width:145px;height:145px;border-radius:50%;display:grid;place-items:center;flex:none;background:conic-gradient(var(--green) ''' + str(coverage) + '''%,#2b3a53 0)}
.donut div{background:var(--panel);width:112px;height:112px;border-radius:50%;display:grid;place-content:center;text-align:center;font-size:27px;font-weight:800}.donut small{font-size:11px;color:var(--muted);font-weight:400}
.legend{flex:1;display:grid;gap:12px;color:var(--muted)}.legend span{display:flex;justify-content:space-between;gap:12px}.legend b{color:var(--txt)}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px}
.dot.high{background:var(--green)}.dot.medium{background:var(--yellow)}.dot.low{background:var(--red)}.bars{display:grid;gap:12px}
.barrow{display:grid;grid-template-columns:140px 1fr 42px;gap:10px;align-items:center;font-size:12px}.barrow span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#d4def0}
.bar,.meter{height:8px;border-radius:20px;background:#2b3a53;overflow:hidden}.bar i,.meter i{display:block;height:100%;border-radius:20px}
.high{background:var(--green)}.medium{background:var(--yellow)}.low{background:var(--red)}
.tools{display:flex;gap:10px;flex-wrap:wrap;justify-content:space-between;margin:16px 0}input,select,button{border:1px solid var(--line);background:#0e182a;color:var(--txt);padding:10px 12px;border-radius:9px}input{min-width:230px}button{cursor:pointer;background:#263f67}
.tablewrap{overflow:auto;border:1px solid var(--line);border-radius:11px}table{border-collapse:collapse;width:100%;min-width:920px;font-size:12px}
th{background:#1d2c45;color:#b9c8df;text-align:left;text-transform:uppercase;font-size:10px;letter-spacing:.7px}th,td{padding:12px;border-bottom:1px solid #263650}td{color:#dce6f5}tr:hover td{background:#1a2940}
.filename{font-weight:700;min-width:170px}.meter{display:inline-block;width:76px;vertical-align:middle;margin-right:8px}.tag{padding:4px 8px;border-radius:20px;font-size:10px;font-weight:800}
.tag.high{color:var(--green);background:#173b37}.tag.medium{color:var(--yellow);background:#42351e}.tag.low{color:var(--red);background:#48272e}.lines{color:var(--muted);max-width:220px}
footer{display:flex;justify-content:space-between;color:var(--muted);font-size:11px;margin-top:16px}
@media(max-width:850px){.cards{grid-template-columns:repeat(2,1fr)}.twocol{grid-template-columns:1fr}header{flex-direction:column}}
@media(max-width:520px){main{padding:20px 12px}.value{font-size:26px}.summary{flex-direction:column;align-items:start}}
@media print{body{background:white;color:#111}.tools{display:none}main{max-width:none}}
</style></head><body><main>
<header><div><div class="kicker">Calidad de software · Informe de pruebas</div><h1>Gestión de Cursos</h1><p>Dashboard de ejecución y cobertura de pruebas automatizadas</p></div><div class="date">Generado: ''' + stamp + '''</div></header>
<section class="cards">
<div class="card"><div class="label">Cobertura de código</div><div class="value green-text">''' + f'{coverage}%' + '''</div><div class="note">Archivos incluidos en este dashboard</div></div>
<div class="card"><div class="label">Pruebas ejecutadas</div><div class="value blue-text">''' + str(TESTS_TOTAL) + '''</div><div class="note">Suite automatizada Django</div></div>
<div class="card"><div class="label">Pruebas aprobadas</div><div class="value green-text">''' + str(TESTS_PASSED) + '''</div><div class="note">''' + str(pass_rate) + '''% de aprobación</div></div>
<div class="card"><div class="label">Pruebas fallidas</div><div class="value green-text">''' + str(TESTS_FAILED) + '''</div><div class="note">Última ejecución confirmada</div></div></section>
<section class="twocol"><div class="panel"><h2>Resumen de cobertura</h2><p class="sub">Instrucciones ejecutadas frente a pendientes</p>
<div class="summary"><div class="donut"><div>''' + f'{coverage}%' + '''<small>cubierto</small></div></div><div class="legend">
<span><label><i class="dot high"></i>Ejecutadas</label><b>''' + f'{covered:,}' + '''</b></span><span><label><i class="dot low"></i>Pendientes</label><b>''' + f'{missing:,}' + '''</b></span><span><label>Total instrucciones</label><b>''' + f'{statements:,}' + '''</b></span><hr style="width:100%;border:0;border-top:1px solid var(--line)">
<span><label><i class="dot high"></i>Cobertura alta (≥85%)</label><b>''' + str(high) + ''' archivos</b></span><span><label><i class="dot medium"></i>Cobertura media (60–84%)</label><b>''' + str(medium) + ''' archivos</b></span><span><label><i class="dot low"></i>Cobertura baja (&lt;60%)</label><b>''' + str(low) + ''' archivos</b></span></div></div></div>
<div class="panel"><h2>Archivos mejor cubiertos</h2><p class="sub">Hasta 10 archivos con mayor cobertura</p><div class="bars">''' + ''.join(bars) + '''</div></div></section>
<section class="panel"><h2>Detalle por archivo</h2><p class="sub">Busca archivos y filtra por nivel. Las líneas pendientes orientan futuras pruebas.</p>
<div class="tools"><input id="q" placeholder="Buscar archivo..." type="search"><select id="f"><option value="all">Todos los niveles</option><option value="high">Alta (≥85%)</option><option value="medium">Media (60–84%)</option><option value="low">Baja (&lt;60%)</option></select><button onclick="window.print()">Imprimir / Guardar PDF</button></div>
<div class="tablewrap"><table><thead><tr><th>Archivo</th><th>Instrucciones</th><th>Ejecutadas</th><th>Pendientes</th><th>Cobertura</th><th>Nivel</th><th>Líneas pendientes</th></tr></thead><tbody id="rows">''' + ''.join(rows) + '''</tbody></table></div><p id="empty" style="display:none;padding:18px;text-align:center">No se encontraron archivos.</p></section>
<footer><span>Fuente: Coverage.py · coverage.json</span><span>Gestión de Cursos · Reporte de testing</span></footer></main>
<script>const q=document.getElementById('q'),f=document.getElementById('f'),rs=[...document.querySelectorAll('#rows tr')];
function filterRows(){let n=0;rs.forEach(r=>{let ok=r.dataset.name.includes(q.value.toLowerCase())&&(f.value==='all'||r.dataset.level===f.value);r.style.display=ok?'':'none';if(ok)n++});document.getElementById('empty').style.display=n?'none':'block'}
q.addEventListener('input',filterRows);f.addEventListener('change',filterRows);</script></body></html>'''

OUTPUT.write_text(page, encoding='utf-8')
print(f'Dashboard generado: {OUTPUT}')
print(f'Cobertura recalculada excluyendo tests, migraciones y management: {coverage}%')
print(f'Archivos incluidos: {len(files)}')
