#!/usr/bin/env python3
"""Post-process a PptxGenJS-generated .pptx so PowerPoint opens it without the
"needs to be repaired" dialog. Remediates known PptxGenJS defects (gitbrent/PptxGenJS
issues #1441, #1442, #1444, #1449): phantom [Content_Types].xml overrides, malformed
notesMaster, unused extension defaults, empty scaffold dirs, <p:sp> without <p:txBody>,
and <p:bgPr> missing <a:effectLst/>. Rewrites the file in place.

Usage: postprocess_pptx.py file.pptx [file2.pptx ...]
"""
import sys, re, zipfile, shutil, os

EMPTY_TXBODY = ('<p:txBody><a:bodyPr/><a:lstStyle/>'
                '<a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody>')

def fix_slide_xml(x):
    stats = {"txbody": 0, "effectlst": 0}
    # p:sp missing p:txBody -> insert empty txBody before </p:sp> (txBody is the last child)
    def add_txbody(m):
        sp = m.group(0)
        if '<p:txBody>' in sp:
            return sp
        stats["txbody"] += 1
        return sp[:-len('</p:sp>')] + EMPTY_TXBODY + '</p:sp>'
    x = re.sub(r'<p:sp>.*?</p:sp>', add_txbody, x, flags=re.S)
    # p:bgPr missing a:effectLst -> insert before </p:bgPr>
    def add_effect(m):
        bg = m.group(0)
        if '<a:effectLst' in bg:
            return bg
        stats["effectlst"] += 1
        return bg[:-len('</p:bgPr>')] + '<a:effectLst/>' + '</p:bgPr>'
    x = re.sub(r'<p:bgPr>.*?</p:bgPr>', add_effect, x, flags=re.S)
    return x, stats

def process(path):
    zin = zipfile.ZipFile(path)
    names = zin.namelist()
    files = {n: zin.read(n) for n in names if not n.endswith('/')}
    zin.close()

    actual = lambda pat: {n.split('/')[-1] for n in files if re.fullmatch(pat, n)}
    masters = actual(r'ppt/slideMasters/slideMaster\d+\.xml')
    layouts = actual(r'ppt/slideLayouts/slideLayout\d+\.xml')

    # 1. drop notes infrastructure files
    dropped = [n for n in files if n.startswith(('ppt/notesMasters/', 'ppt/notesSlides/'))]
    for n in dropped:
        del files[n]

    # 2. [Content_Types].xml: phantom master/layout overrides, notes overrides, unused defaults
    ct = files['[Content_Types].xml'].decode('utf-8')
    ct = re.sub(r'<Override\s+PartName="/ppt/slideMasters/([^"]+)"[^>]*/>',
                lambda m: m.group(0) if m.group(1) in masters else '', ct)
    ct = re.sub(r'<Override\s+PartName="/ppt/slideLayouts/([^"]+)"[^>]*/>',
                lambda m: m.group(0) if m.group(1) in layouts else '', ct)
    ct = re.sub(r'<Override\s+PartName="/ppt/notes(Masters|Slides)/[^"]*"[^>]*/>', '', ct)
    used_ext = {'xml', 'rels'} | {n.rsplit('.', 1)[-1].lower() for n in files if n.startswith('ppt/media/')}
    ct = re.sub(r'<Default\s+Extension="([^"]+)"[^>]*/>',
                lambda m: m.group(0) if m.group(1).lower() in used_ext else '', ct)
    files['[Content_Types].xml'] = ct.encode('utf-8')

    # 3. presentation.xml: remove notesMasterIdLst; rels: remove notesMaster relationship
    pres = files['ppt/presentation.xml'].decode('utf-8')
    pres = re.sub(r'<p:notesMasterIdLst>.*?</p:notesMasterIdLst>', '', pres, flags=re.S)
    files['ppt/presentation.xml'] = pres.encode('utf-8')
    rels = files['ppt/_rels/presentation.xml.rels'].decode('utf-8')
    rels = re.sub(r'<Relationship[^>]*notesMaster[^>]*/>', '', rels)
    files['ppt/_rels/presentation.xml.rels'] = rels.encode('utf-8')

    # 4. slide rels: remove notesSlide relationships
    for n in list(files):
        if re.fullmatch(r'ppt/slides/_rels/slide\d+\.xml\.rels', n):
            r = files[n].decode('utf-8')
            r2 = re.sub(r'<Relationship[^>]*notesSlide[^>]*/>', '', r)
            if r2 != r:
                files[n] = r2.encode('utf-8')

    # 5. slide XML: txBody + effectLst fixes
    total = {"txbody": 0, "effectlst": 0}
    for n in list(files):
        if re.fullmatch(r'ppt/slides/slide\d+\.xml', n):
            x, stats = fix_slide_xml(files[n].decode('utf-8'))
            files[n] = x.encode('utf-8')
            for k in total:
                total[k] += stats[k]

    # 6. repack (charts/embeddings scaffolding disappears with the dir entries;
    #    any files under them would have been kept, but PptxGenJS leaves them empty)
    tmp = path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for n, data in files.items():
            zout.writestr(n, data)
    shutil.move(tmp, path)
    print(f"{path}: -{len(dropped)} notes files, +{total['txbody']} txBody, "
          f"+{total['effectlst']} effectLst, content-types cleaned")

for p in sys.argv[1:]:
    process(p)
