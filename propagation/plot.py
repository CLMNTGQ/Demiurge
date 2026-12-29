"""One cell per integrated perturbation, with the original 5 mm tolerance."""
import csv
from html import escape
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
COLORS=('#e7eef1','#a2c3d0','#f5bf63','#d3613a','#802847')


def draw(path):
    xy={}
    for c in (2,5,6):
        with (ROOT/f'results/samples_{c}.csv').open() as f:
            for r in csv.DictReader(f):
                if int(r['start_ms'])>=0 and int(r['end_ms'])==2400:
                    key=c,r['seed'],float(r['dt_ms']),r['plate'],int(r['start_ms'])
                    if key in xy:
                        raise ValueError('Repeated scheduled branch')
                    xy[key]=float(r['xy_mm'])
    assert len(xy)==756
    doc=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1116" viewBox="0 0 1120 1116" role="img">',
         '<title>Endpoint displacement after one switched motor interval</title>',
         '<desc>Each cell measures XY drift after 2.4 seconds in mm for one time, settlement, command, grid and surface. Warm colors exceed 5 mm.</desc>',
         '<rect width="1120" height="1116" fill="white"/>',
         '<g font-family="Arial, Helvetica, sans-serif" fill="#192d3a">']
    def label(x,y,s,size=14,bold=400,anchor='start'):
        doc.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{bold}">{escape(str(s))}</text>')
    def box(x,y,w,h,fill,title=''):
        doc.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{fill}"><title>{escape(title)}</title></rect>')
    label(26,38,'Which 5 ms intervals change the endpoint?',27,700)
    label(26,65,'XY drift after 2.4 s relative to a native walk from the same launch. Each cell represents one switched interval.',16)
    for i,s in enumerate(('≤1 mm','1–5 mm','>5–10 mm','>10–20 mm','>20 mm')):
        box(27+155*i,87,23,16,COLORS[i])
        label(58+155*i,101,s)
    label(22,145,'Start',14,700)
    label(122,145,'Native ms',14,700)
    label(208,145,'Plate',14,700)
    label(602,130,'Start of altered interval (ms)',14,700,'middle')
    for t in range(0,401,40):
        label(285+31*(t//20),149,t,13,400,'middle')
    label(977,145,'>5 mm',14,700,'middle')
    label(1060,145,'Max mm',14,700,'middle')
    for j,(c,name) in enumerate([(2,'Arc'),(5,'Turn'),(6,'Forward')]):
        y=160+307*j
        box(16,y,1084,28,'#edf3f5')
        count=sum(v>5 for k,v in xy.items() if k[0]==c)
        label(26,y+20,f'Command {c}  ·  {name}',16,700)
        label(1088,y+20,f'{count} / 252 above 5 mm',15,700,'end')
        for s,seed in enumerate(('20261222','62027101','62027102')):
            for k,(h,p) in enumerate(((.625,'fast'),(.625,'slow'),(.3125,'fast'),(.3125,'slow'))):
                top=y+34+s*89+k*21
                if k==0:
                    label(22,top+45,seed,14,700)
                if k%2==0:
                    label(153,top+24,h,14,400,'middle')
                label(208,top+14,p)
                values=[xy[c,seed,h,p,t] for t in range(0,401,20)]
                for i,v in enumerate(values):
                    fill=COLORS[sum(v>x for x in (1,5,10,20))]
                    box(271+i*31,top,29,19,fill,f'{i*20} ms, {v:.4f} mm')
                label(977,top+14,sum(v>5 for v in values),14,400,'middle')
                label(1060,top+14,f'{max(values):.2f}',14,400,'middle')
    label(23,1102,'Warm cells exceed 5 mm. The same three launch seeds recur throughout. Cells are dependent engineering cases.',14)
    doc.append('</g></svg>')
    path.write_text('\n'.join(doc)+'\n')


if __name__=='__main__':
    draw(Path(sys.argv[1]))
