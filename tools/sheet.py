# Keeps tools/teksten.xlsx in step with the site. Standard library only.
# On every build (tools/build.py calls sync_sheet at the end):
#   - column C (Item) and E (Huidige tekst) show what the site uses now;
#   - a text the site uses that has no row yet gets a row (placed with its group);
#   - a row the site no longer uses goes, unless column F (Jouw tekst) is filled in: then it stays, marked as unused.
#     So does an empty row for a text that has nothing to fill in (no text and no label in META).
# Column F is never changed. The header rows, the yellow column and the column widths stay as they are.
# The file is only written when something changed, and never while Excel has it open.
import html, os, re, zipfile

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
UNUSED = '(Wordt niet meer gebruikt) '

def _shared(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    xml = z.read('xl/sharedStrings.xml').decode()
    return [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, flags=re.S))) for si in re.findall(r'<si>(.*?)</si>', xml, flags=re.S)]

def _cell_text(cell, shared):
    if 't="s"' in cell:
        v = re.search(r'<v>(\d+)</v>', cell); return shared[int(v.group(1))] if v else ''
    if 't="inlineStr"' in cell:
        return html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', cell, flags=re.S)))
    return ''

def _sheet_path(z, name):
    wb = z.read('xl/workbook.xml').decode(); rels = z.read('xl/_rels/workbook.xml.rels').decode()
    sheet = next(s for s in re.findall(r'<sheet [^>]*/>', wb) if f'name="{name}"' in s)
    rid = re.search(r'r:id="([^"]+)"', sheet).group(1)
    rel = next(r for r in re.findall(r'<Relationship [^>]*/>', rels) if f'Id="{rid}"' in r)
    return 'xl/' + re.search(r'Target="([^"]+)"', rel).group(1).lstrip('/').replace('xl/', '', 1)

def _esc(s):
    return html.escape(s, quote=False)

def _str_cell(ref, style, text):
    if not text: return f'<c r="{ref}" s="{style}"/>'
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{_esc(text)}</t></is></c>'

def plain(text):
    """What a text looks like for a person: no tags, no entities; a placeholder ([WRITE: …]) is shown as —."""
    t = html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()
    return '—' if not t or t.startswith('[') else t

def sync_sheet(path, used, meta, keep_order_of=None):
    """used: {id: default text, in the order the build met them}. meta: {id: dict(plek=, item=, about=)} for labels
    the build knows (overrides the sheet for plek/item; about only fills in rows that have none)."""
    if not os.path.exists(path): return 'no sheet'
    lock = os.path.join(os.path.dirname(path) or '.', '~$' + os.path.basename(path))
    if os.path.exists(lock): return 'skipped: the sheet is open in Excel (close it and build again)'
    z = zipfile.ZipFile(path)
    shared = _shared(z)
    sp = _sheet_path(z, 'Teksten')
    xml = z.read(sp).decode()
    a, b = xml.index('<sheetData>') + len('<sheetData>'), xml.index('</sheetData>')
    head, body, tail = xml[:a], xml[a:b], xml[b:]
    rows = re.findall(r'<row [^>]*>.*?</row>|<row [^>]*/>', body, flags=re.S)
    top, data = [], []
    for r in rows:
        n = int(re.search(r'<row r="(\d+)"', r).group(1))
        cells = {re.match(r'[A-Z]+', re.search(r'r="([A-Z]+\d+)"', c).group(1)).group(0): c
                 for c in re.findall(r'<c [^>]*?/>|<c [^>]*?>.*?</c>', r, flags=re.S)}
        get = lambda col: _cell_text(cells.get(col, ''), shared)
        if n <= 4: top.append(r); continue
        key = get('A')
        if '.' not in key or ' ' in key: continue          # the count row at the bottom is written again below
        data.append(dict(id=key, plek=get('B'), item=get('C'), about=get('D'), now=get('E'), mine=get('F')))
    # ---- the new list of rows
    by_id = {d['id']: d for d in data}
    out = []
    for d in data:
        if d['id'] in used and (d['mine'].strip() or plain(used[d['id']]) != '—' or d['id'] in meta):
            m = meta.get(d['id'], {})
            about = d['about'][len(UNUSED):] if d['about'].startswith(UNUSED) else d['about']
            out.append(dict(d, plek=m.get('plek', d['plek']), item=m.get('item', d['item']), about=about or m.get('about', ''),
                            now=plain(used[d['id']])))
        elif d['mine'].strip():
            out.append(dict(d, about=d['about'] if d['about'].startswith(UNUSED) else UNUSED + d['about']))
        # else: not used and not filled in, so the row goes
    added = []
    for key, default in used.items():
        if key in by_id or plain(default) == '—' and key not in meta: continue   # a placeholder only gets a row when it has a label
        m = meta.get(key, {})
        row = dict(id=key, plek=m.get('plek', ''), item=m.get('item', key.split('.')[-1]), about=m.get('about', ''), now=plain(default), mine='')
        same = [i for i, d in enumerate(out) if d['plek'] == row['plek']]
        out.insert(same[-1] + 1 if same else len(out), row); added.append(key)
    kept = {d['id'] for d in out}
    removed = [d['id'] for d in data if d['id'] not in kept]
    # ---- write the sheet: rows 1–4 as they were, then one row per text (styles of the original first text row)
    last = 4 + len(out)
    lines = []
    for i, d in enumerate(out):
        n = 5 + i
        lines.append(f'<row r="{n}" spans="1:8" ht="48" customHeight="1">'
                     + _str_cell(f'A{n}', 3, d['id']) + _str_cell(f'B{n}', 4, d['plek']) + _str_cell(f'C{n}', 4, d['item'])
                     + _str_cell(f'D{n}', 4, d['about']) + _str_cell(f'E{n}', 4, d['now']) + _str_cell(f'F{n}', 5, d['mine'])
                     + f'<c r="G{n}" s="6"><f>LEN(F{n})</f></c>'
                     + f'<c r="H{n}" s="7" t="str"><f>IF(LEN(TRIM(F{n}))&gt;0,"✓","")</f></c></row>')
    n = last + 1
    lines.append(f'<row r="{n}" spans="1:8">' + _str_cell(f'A{n}', 8, 'Ingevuld')
                 + f'<c r="B{n}" s="9" t="str"><f>COUNTIF(H5:H{last},"✓")&amp;" van "&amp;ROWS(H5:H{last})</f></c></row>')
    new_body = ''.join(top) + ''.join(lines)
    new_head = re.sub(r'<dimension ref="[^"]*"/>', f'<dimension ref="A1:H{n}"/>', head)
    new_tail = re.sub(r'sqref="G5:G\d+"', f'sqref="G5:G{last}"', tail)
    new_xml = new_head + new_body + new_tail
    # Compare by content, so a build with nothing new leaves the file alone.
    old_rows = [(d['id'], d['plek'], d['item'], d['about'], d['now'], d['mine']) for d in data]
    new_rows = [(d['id'], d['plek'], d['item'], d['about'], d['now'], d['mine']) for d in out]
    if old_rows == new_rows: z.close(); return 'up to date'
    # ---- write the package: the new sheet, no calcChain (Excel rebuilds it), and Excel recalculates on opening
    files = {}
    for info in z.infolist():
        if info.filename == 'xl/calcChain.xml': continue
        data_ = z.read(info.filename)
        if info.filename == sp: data_ = new_xml.encode()
        elif info.filename == '[Content_Types].xml':
            data_ = re.sub(rb'<Override PartName="/xl/calcChain.xml"[^>]*/>', b'', data_)
        elif info.filename == 'xl/_rels/workbook.xml.rels':
            data_ = re.sub(rb'<Relationship [^>]*Target="calcChain.xml"[^>]*/>', b'', data_)
        elif info.filename == 'xl/workbook.xml':
            data_ = re.sub(rb'<calcPr([^>]*?)(?: fullCalcOnLoad="1")?/>', rb'<calcPr\1 fullCalcOnLoad="1"/>', data_)
        files[info] = data_
    z.close()
    tmp = path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out_z:
        for info, d in files.items(): out_z.writestr(info, d)
    os.replace(tmp, path)
    return f'updated: {len(out)} rows' + (f', added {", ".join(added)}' if added else '') + (f', removed {", ".join(removed)}' if removed else '')
