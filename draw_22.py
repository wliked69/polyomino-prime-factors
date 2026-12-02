"""Make a zoomable, self-contained SVG of all 50 lower-bound certificates."""
from pathlib import Path
import json
from xml.etree import ElementTree as E

HERE=Path(__file__).resolve().parent


def make(src,dest):
    r=json.loads(src.read_text(encoding='utf-8'))['22']
    factors=r['factors']
    svg=E.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 1160 688',
                         'width':'1160','height':'688','role':'img','aria-labelledby':'title desc'})
    E.SubElement(svg,'title',id='title').text='同一 22 格轮廓的 50 种十一格素拼块'
    E.SubElement(svg,'desc',id='desc').text='每一幅中，两种颜色是同一种十一格形的两个全等副本。'
    E.SubElement(svg,'rect',width='1160',height='688',fill='#f6f4ef')
    def label(x,y,t,size,weight='400'):
        E.SubElement(svg,'text',x=str(x),y=str(y),fill='#1c393e',
                     attrib={'font-family':'Microsoft YaHei, Noto Sans CJK SC, sans-serif',
                             'font-size':str(size),'font-weight':weight}).text=t
    label(22,44,'同一个 22 格轮廓，50 种十一格素拼块',32,'700')
    label(22,76,'每幅图由两块全等拼块组成；旋转或翻面不另计。每种因子只画一种铺法。',16)
    for i,f in enumerate(factors):
        assert f['area']==11 and len(f['placements'])==2
        colors=('#68acb4','#f0b36e')
        top=92+(i//10)*114
        x0=16+(i%10)*114
        E.SubElement(svg,'rect',x=str(x0),y=str(top),width='106',height='106',rx='6',
                     fill='#ffffff',stroke='#cad2cb')
        label(x0+9,top+21,f'{i+1:02d}',14,'700')
        for color,part in zip(colors,f['placements']):
            pts={(y,x) for x,y in part}
            assert len(pts)==11
            for x,y in sorted(pts):
                a=x0+11+14*x
                b=top+33+14*y
                E.SubElement(svg,'rect',x=str(a),y=str(b),width='14',height='14',
                             fill=color,stroke='#dce6e3',attrib={'stroke-width':'0.65'})
            for x,y in sorted(pts):
                a=x0+11+14*x; b=top+33+14*y
                for q,(u,v,w,z) in (((x-1,y),(0,0,0,14)),((x+1,y),(14,0,14,14)),
                                     ((x,y-1),(0,0,14,0)),((x,y+1),(0,14,14,14))):
                    if q not in pts:
                        E.SubElement(svg,'path',d=f'M{a+u} {b+v} L{a+w} {b+z}',
                                     stroke='#18363b',attrib={'stroke-width':'1.35'})
    label(22,679,'数据：exact-results.json。50 种拼块的不全等性、素性和逐格覆盖已分别复核。',13)
    E.ElementTree(svg).write(dest,encoding='utf-8',xml_declaration=True)


if __name__=='__main__':
    make(HERE/'exact-results.json',HERE/'22格-50种铺法.svg')
