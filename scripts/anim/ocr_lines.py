import csv,glob,collections,sys
def lines(f):
    rows=[r for r in csv.DictReader(open(f),delimiter='\t',quoting=csv.QUOTE_NONE) if r['text'].strip() and float(r['conf'])>30]
    g=collections.OrderedDict()
    for r in rows:
        g.setdefault((r['block_num'],r['par_num'],r['line_num']),[]).append(r)
    out=[]
    for ws in g.values():
        x=min(int(w['left']) for w in ws); y=min(int(w['top']) for w in ws)
        x2=max(int(w['left'])+int(w['width']) for w in ws); y2=max(int(w['top'])+int(w['height']) for w in ws)
        out.append((y,x,x2,y2,' '.join(w['text'] for w in ws)))
    return sorted(out)
for f in sorted(glob.glob('ocr/*.tsv')):
    with open(f[:-4]+'.lines.txt','w') as o:
        for y,x,x2,y2,t in lines(f): o.write(f"{x},{y},{x2},{y2}\t{t}\n")
