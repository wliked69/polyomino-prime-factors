"""Optional PNG illustration; mathematical checks do not need Pillow or fonts."""
from pathlib import Path
import argparse
import json
from PIL import Image, ImageDraw, ImageFont


def draw(src,out,regular,bold):
    pair=json.loads(src.read_text(encoding='utf-8'))['pair']
    owners=[{tuple(pt):i for i,piece in enumerate(tiling) for pt in piece} for tiling in pair]
    assert set(owners[0])==set(owners[1]) and len(owners[0])==25
    changed={p for p,i in owners[0].items() if owners[1][p]!=i}
    assert len(changed)==5
    ink,muted='#203741','#445e64'
    palette=['#a8cce3','#efbd99','#8acfc3','#bbb2dc','#e5d38d']
    font=lambda s,b=False:ImageFont.truetype(str(bold if b else regular),s)
    im=Image.new('RGB',(1010,444),'#f4f5ef')
    d=ImageDraw.Draw(im)
    d.text((31,15),'同一个 25 格轮廓，两种素因子',font=font(31,True),fill=ink)
    d.text((32,64),'每幅图只用一种五格拼块，恰好五份。字母标出各份拼块。',font=font(17),fill=muted)
    minx=min(x for x,y in owners[0])
    maxy=max(y for x,y in owners[0])
    cell=36
    for side,(mapping,title) in enumerate(zip(owners,('五格直条','四格直条加一个侧格'))):
        bx=27+side*494
        d.rounded_rectangle((bx,106,bx+465,382),radius=14,fill='white',outline='#d4ded8',width=1)
        d.text((bx+20,115),title,font=font(20,True),fill=ink)
        x0,y0=bx+70,152
        def corner(x,y):
            return x0+(x-minx)*cell,y0+(maxy-y)*cell
        for (x,y),i in mapping.items():
            a,b=corner(x,y)
            d.rectangle((a,b,a+cell,b+cell),fill=palette[i])
        for (x,y),i in mapping.items():
            a,b=corner(x,y)
            edges=[((x-1,y),(a,b,a,b+cell)),((x+1,y),(a+cell,b,a+cell,b+cell)),
                   ((x,y-1),(a,b+cell,a+cell,b+cell)),((x,y+1),(a,b,a+cell,b))]
            for q,seg in edges:
                if mapping.get(q)==i:
                    d.line(seg,fill='#849997',width=1)
                else:
                    d.line(seg,fill=ink,width=2)
            d.text((a+cell/2,b+cell/2),chr(65+i),font=font(17,True),fill=ink,anchor='mm')
            if (x,y) in changed:
                d.ellipse((a+cell-11,b+4,a+cell-4,b+11),fill='#a03932',outline='white',width=1)
    d.ellipse((33,407,42,416),fill='#a03932')
    d.text((53,397),'只有带红点的五格换了归属；轮廓不动，也没有漏格或重叠。',font=font(18),fill=muted)
    im.save(out)


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src',type=Path,default=root/'25格-双铺法.json')
    ap.add_argument('--out',type=Path,default=root/'25格-双铺法.png')
    ap.add_argument('--regular',type=Path,default=Path('C:/Windows/Fonts/msyh.ttc'))
    ap.add_argument('--bold',type=Path,default=Path('C:/Windows/Fonts/msyhbd.ttc'))
    a=ap.parse_args()
    draw(a.src,a.out,a.regular,a.bold)
