"""Optional exact scientific figures from the JSON witnesses (Pillow + a CJK font).
The mathematical solvers and independent checks do not require Pillow or fonts.
"""
from pathlib import Path
import argparse
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BG, INK, MUTED = '#F4F3EF', '#19323A', '#425B62'
PALETTE = ['#74B7C3','#F1B56E','#A0BB86','#B5A5D3','#EE9492','#A0AED1',
           '#D9C774','#E5A4CE','#84BB9F','#B9C3CC']


def draw_sheet(n, entry, font_path, bold_path, out):
    fn = lambda size,bold=False: ImageFont.truetype(str(bold_path if bold else font_path),size)
    winner, = entry['winners']
    main_area = n//2
    factors = winner['factors']
    small = [f for f in factors if f['area'] != main_area]
    large = [f for f in factors if f['area'] == main_area]
    cols = 5 if n == 18 else 6
    width, pad, gap, card_h = 1152, 36, 12, 136
    card_w = (width-2*pad-(cols-1)*gap)//cols
    large_rows = (len(large)+cols-1)//cols
    large_y = 375
    height = large_y + large_rows*(card_h+gap) + 47
    im = Image.new('RGB',(width,height),BG)
    d = ImageDraw.Draw(im)

    def write(x,y,t,size,color=INK,bold=False):
        d.text((x,y),t,font=fn(size,bold),fill=color,anchor='lt')

    write(pad,23,'多格骨牌  /  计数证书',16,MUTED,True)
    write(pad,52,f'同一个 {n} 格图形，{len(factors)} 种素拼块',39,INK,True)
    write(pad,111,'每张小图只用一种拼块。不同颜色表示它的不同副本；旋转和翻面不另计种类。',20,MUTED)
    d.line((pad,150,width-pad,150),fill='#A5B2AF',width=1)

    def card(x,y,rows,label,blank=False):
        d.rounded_rectangle((x,y,x+card_w,y+card_h),radius=12,fill='#FFFFFF',outline='#D0D9D6')
        write(x+12,y+9,label,16,MUTED,True)
        # Transpose the tall witness so that all board outlines read left-to-right.
        grid = [''.join(a) for a in zip(*rows)]
        cw = min((card_w-26)//len(grid[0]),(card_h-44)//len(grid))
        sx = x+(card_w-len(grid[0])*cw)//2
        sy = y+34+(card_h-40-len(grid)*cw)//2
        for v,line in enumerate(grid):
            for u,ch in enumerate(line):
                if ch == '.':
                    continue
                xx, yy = sx+u*cw, sy+v*cw
                color = '#607E83' if blank else PALETTE[ord(ch)-65]
                d.rectangle((xx,yy,xx+cw,yy+cw),fill=color)
        for v,line in enumerate(grid):
            for u,ch in enumerate(line):
                if ch == '.':
                    continue
                xx,yy = sx+u*cw,sy+v*cw
                for du,dv,edge in ((-1,0,(xx,yy,xx,yy+cw)),(1,0,(xx+cw,yy,xx+cw,yy+cw)),
                                   (0,-1,(xx,yy,xx+cw,yy)),(0,1,(xx,yy+cw,xx+cw,yy+cw))):
                    a,b = u+du,v+dv
                    other = grid[b][a] if 0<=b<len(grid) and 0<=a<len(line) else '.'
                    if other==ch:
                        d.line(edge,fill='#D9E0DD',width=1)
                    else:
                        d.line(edge,fill=INK,width=2)

    s = small[0]['area']
    write(pad,169,f'轮廓与小拼块   /   {len(small)} 种 {s} 格因子',20,INK,True)
    card(pad,198,winner['board'],'最优轮廓',True)
    for i,f in enumerate(small,1):
        card(pad+i*(card_w+gap),198,f['cover'],f'{i:02d}  /  {s} 格')
    write(pad,345,f'用两块拼满   /   {len(large)} 种 {main_area} 格因子',20,INK,True)
    for i,f in enumerate(large):
        r,c = divmod(i,cols)
        card(pad+c*(card_w+gap),large_y+r*(card_h+gap),f['cover'],
             f'{i+len(small)+1:02d}  /  {main_area} 格')
    write(pad,height-35,'图源：逐格核验过的铺法证书。每种因子只展示一种铺法。',16,MUTED)
    im.save(out, optimize=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--font',type=Path,default=Path('C:/Windows/Fonts/msyh.ttc'))
    ap.add_argument('--bold',type=Path,default=Path('C:/Windows/Fonts/msyhbd.ttc'))
    args = ap.parse_args()
    data = json.loads((ROOT/'results.json').read_text(encoding='utf-8'))
    for n in (18,20):
        draw_sheet(n,data[str(n)],args.font,args.bold,ROOT/f'tilings-{n}.png')
