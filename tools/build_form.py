"""Builds the service record forms used by index.html (spreadsheet parts + matching print layout).
Run: python3 tools/build_form.py   Rewrites the <script id="recForm"> block. Holds no customer data."""
import re,base64,json,io,zipfile,html
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.drawing.image import Image as XI
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import CellIsRule
SRC='index.html'; s=open(SRC,encoding='utf8').read()
logo=base64.b64decode(re.search(r'data:image/jpeg;base64,([A-Za-z0-9+/=]{200,})',s).group(1))
F='Arial'; G='304B49'; SAGE='DCE6E1'; WARM='F3DCC4'; LINE=Side(style='thin',color='9AA8A2'); BOX=Border(left=LINE,right=LINE,top=LINE,bottom=LINE)
DT='d mmm yyyy'
def page(ws,foot):
    for i in range(1,13): ws.column_dimensions[L(i)].width=8.6
    ws.sheet_view.showGridLines=False; ps=ws.page_setup; ps.orientation='portrait'; ps.paperSize=1; ps.fitToWidth=1; ps.fitToHeight=1; ws.sheet_properties.pageSetUpPr.fitToPage=True
    m=ws.page_margins; m.left=m.right=.45; m.top=.4; m.bottom=.45; ws.print_options.horizontalCentered=True
    ws.oddFooter.left.text='TopSheetz service record'; ws.oddFooter.right.text=foot
class P:
    def __init__(s,ws,size=9): s.ws=ws; s.r=1; s.z=size
    def cell(s,c1,c2,v,b=False,fill=None,col='1F2A28',al='left',size=None,box=True,nf=None,it=False):
        r=s.r; ws=s.ws
        if c2>c1: ws.merge_cells(start_row=r,end_row=r,start_column=c1,end_column=c2)
        c=ws.cell(r,c1); c.value=v; c.font=Font(name=F,size=size or s.z,bold=b,color=col,italic=it); c.alignment=Alignment(horizontal=al,vertical='center',wrap_text=True,indent=1 if al=='left' and box else 0)
        if nf: c.number_format=nf
        for k in range(c1,c2+1):
            if box: ws.cell(r,k).border=BOX
            if fill: ws.cell(r,k).fill=PatternFill('solid',fgColor=fill)
    def nxt(s,h=15): s.ws.row_dimensions[s.r].height=h; s.r+=1
    def head(s,t): s.nxt(5); s.cell(1,12,t,True,G,'FFFFFF',size=s.z+.5); s.nxt(15)
    def pairs(s,items,h=16):
        for a,b,lab,c,d,v,*nf in items: s.cell(a,b,lab,True,SAGE); s.cell(c,d,v,nf=nf[0] if nf else None)
        s.nxt(h)
    def row(s,items,h=14,**k):
        for a,b,t in items: s.cell(a,b,t,**k)
        s.nxt(h)
def top(p,auto):
    im=XI(io.BytesIO(logo)); r=im.height/im.width; im.width=92; im.height=int(92*r); p.ws.add_image(im,'A1')
    p.cell(3,8,'Service record',True,size=18,box=False,col=G); p.cell(9,10,'Record no.',True,SAGE); p.cell(11,12,'{{no}}'); p.nxt(20)
    p.cell(3,8,'TopSheetz Mobile Ski Tuning · topsheetz.ca',box=False); p.cell(9,10,'Keep until at least',True,SAGE); p.cell(11,12,'{{keep}}',nf=DT); p.nxt(16)
    auto['banner']=[p.r,78,18]; p.cell(3,12,'{{banner}}',True,WARM,'7A3E12'); p.nxt(18)
    p.head('1. Shop, customer and dates')
    p.pairs([(1,2,'Tune location',3,8,'{{place}}'),(9,10,'Date work done',11,12,'{{wdate}}',DT)])
    p.pairs([(1,2,'Shop address',3,8,'{{addr}}'),(9,10,'Date received',11,12,'{{rdate}}',DT)])
    p.pairs([(1,2,'Shop phone',3,4,'{{sphone}}'),(5,6,'Shop email',7,8,'{{email}}'),(9,10,'Shopify order',11,12,'{{order}}')])
    p.pairs([(1,2,'Customer',3,8,'{{cust}}'),(9,10,'Phone',11,12,'{{cphone}}')])
    p.pairs([(1,2,'Address',3,12,'{{caddr}}')])
def work(p,n,auto):
    p.head(f'{n}. Work performed'); p.cell(1,12,'{{work}}'); p.nxt(28)
    C=[(1,2),(3,4),(5,6),(7,9),(10,12)]
    p.row([(*c,t) for c,t in zip(C,['Tune settings','Base edge','Side edge','Wax','Iron temperature'])],b=True,fill=SAGE)
    p.row([(*c,t) for c,t in zip(C,['Recommended','{{r_base}}','{{r_side}}','{{r_wax}}','{{r_iron}}'])])
    p.row([(*c,t) for c,t in zip(C,['Actual','{{a_base}}','{{a_side}}','{{a_wax}}','{{a_iron}}'])],b=True)
def cert(p,n,auto):
    p.head(f'{n}. Technician certification'); p.cell(1,12,'{{stmt}}'); p.nxt(26)
    p.pairs([(1,2,'Technician',3,5,'{{tech}}'),(6,7,'Certification',8,12,'{{cert}}')])
    p.pairs([(1,2,'PIN sign-off',3,7,'{{signed}}'),(8,9,'Signature',10,12,None)],38)
    auto['amend']=[p.r,95,15]; p.cell(1,2,'Amendments',True,SAGE); p.cell(3,12,'{{amend}}'); p.nxt(15)
def full():
    wb=Workbook(); ws=wb.active; ws.title='Service record'; page(ws,'Page 1 of 2'); p=P(ws); auto={}; top(p,auto)
    p.head('2. Skier details (settings are based on these)')
    C=[(1,2),(3,4),(5,5),(6,8),(9,10),(11,12)]
    p.row([(*c,t) for c,t in zip(C,['Weight','Height','Age','Skier type','Boot sole length','Boot sole type'])],15,b=True,fill=SAGE,al='center')
    p.row([(*c,'{{%s}}'%t) for c,t in zip(C,['wt','ht','age','type','bsl','sole'])],16,al='center')
    p.head('3. Equipment'); C=[(1,2),(3,5),(6,8),(9,10),(11,12)]
    p.row([(*c,t) for c,t in zip(C,['Item','Brand','Model','Size','Serial no.'])],b=True,fill=SAGE)
    for lab,k in [('Skis','sk'),('Boots','bt'),('Bindings','bd')]:
        p.cell(1,2,lab,True)
        for (a,b),x in zip(C[1:],'bmsn'): p.cell(a,b,'{{%s_%s}}'%(k,x))
        p.nxt(15)
    work(p,4,auto)
    p.head('5. Boot and binding inspection')
    chk=re.findall(r'"([^"]+)"',re.search(r'const INSPECT = \[(.*?)\];',s,re.S).group(1)); assert len(chk)==8
    for i in range(0,8,2):
        for k,(a,b,c) in enumerate([(1,5,6),(7,11,12)]): p.cell(a,b,chk[i+k]); p.cell(c,c,'{{i%d}}'%(i+k),True,al='center',size=8)
        p.nxt(14)
    p.head('6. Release settings'); C=[(1,2),(3,4),(5,6),(7,8),(9,10),(11,12)]
    p.row([(*c,t) for c,t in zip(C,['Skier code','Initial setting (chart)','Final: left toe','Final: left heel','Final: right toe','Final: right heel'])],24,b=True,fill=SAGE,al='center')
    p.row([(*c,'{{%s}}'%t) for c,t in zip(C,['code','init','flt','flh','frt','frh'])],18,b=True,al='center',size=11,nf='0.0#')
    p.head('7. Release test at the final settings (torque in N·m, three tests each way, middle value counts)')
    p.row([(1,4,'Direction'),(5,5,'Test 1'),(6,6,'Test 2'),(7,7,'Test 3'),(8,8,'Result'),(9,10,'Allowed range'),(11,12,'Pass or fail')],b=True,fill=SAGE); t0=p.r
    dirs=re.findall(r'"([^"]+)"',re.search(r'const TEST_DIRS = \[(.*?)\];',s,re.S).group(1)); assert len(dirs)==6
    for i,lab in enumerate(dirs):
        p.cell(1,4,lab)
        for k in range(3): p.cell(5+k,5+k,'{{t%d%d}}'%(i,k),al='center')
        p.cell(8,8,'{{h%d}}'%i,True,al='center'); p.cell(9,9,'{{lo%d}}'%i,al='center'); p.cell(10,10,'{{hi%d}}'%i,al='center'); p.cell(11,12,'{{p%d}}'%i,True,al='center'); p.nxt(14)
    p.cell(1,10,'Overall release test result (skis may only be returned as “release tested” when this says PASS)',True,SAGE); p.cell(11,12,'{{overall}}',True,al='center',size=10); ov=p.r; p.nxt(16)
    p.pairs([(1,2,'Test device',3,6,'{{device}}'),(7,9,'Last calibrated',10,12,'{{cal}}',DT)])
    auto['notes']=[p.r,95,26]; p.cell(1,2,'Notes',True,SAGE); p.cell(3,12,'{{notes}}'); p.nxt(26)
    cert(p,8,auto); ws.print_area=f'A1:L{p.r-1}'
    for v,fc,bg in [('PASS','1E5B3A','DDEFE3'),('FAIL','8E1F1F','F6D9D6'),('VOID','8E1F1F','F6D9D6'),('INCOMPLETE','7A3E12','F3DCC4'),('NOT DONE','7A3E12','F3DCC4')]:
        ws.conditional_formatting.add(f'K{t0}:L{ov}',CellIsRule(operator='equal',formula=[f'"{v}"'],font=Font(color=fc,bold=True),fill=PatternFill('solid',bgColor=bg)))
    w=wb.create_sheet('Customer agreement'); q=P(w,10.5); page(w,'Page 2 of 2')
    q.cell(1,8,'Customer agreement',True,size=18,box=False,col=G); q.cell(9,10,'Record no.',True,SAGE); q.cell(11,12,'{{no}}'); q.nxt(26)
    q.cell(1,12,'DRAFT WORDING: these lines only show which points must be covered. The binding maker’s current approved text replaces them before anyone signs.',True,WARM,'7A3E12'); q.nxt(32)
    q.cell(1,2,'Customer',True,SAGE); q.cell(3,7,'{{cust}}'); q.cell(8,9,'Date',True,SAGE); q.cell(10,12,'{{wdate}}',nf=DT); q.nxt(20)
    q.head('Settings to check against the numbers on your bindings'); C=[(1,3),(4,6),(7,9),(10,12)]
    q.row([(*c,t) for c,t in zip(C,['Left toe','Left heel','Right toe','Right heel'])],18,b=True,fill=SAGE,al='center')
    q.row([(*c,'{{%s}}'%t) for c,t in zip(C,['flt','flh','frt','frh'])],24,b=True,al='center',size=13,nf='0.0#')
    q.head('Please read and initial each line')
    for i,t in enumerate(['My weight, height, age, skier type and boot details on this record are accurate.','I have been warned that skiing and snowboarding carry risks, and I accept those risks.','I understand that bindings will not release or hold in every situation, cannot prevent every injury and do not guarantee my safety.','I release the shop and the binding maker from liability and damages, as set out in the approved agreement.','The numbers showing on my bindings match the settings listed above.','I was shown how to use the equipment properly.','For new bindings, I received the maker’s instructions. (Write N/A if not new.)','I will look after the equipment and have it checked again if my weight, ability or boots change.'],1):
        q.cell(1,1,str(i),True,al='center'); q.cell(2,10,t); q.cell(11,12,None); q.nxt(34)
    q.head('Signatures')
    for lab in ['Customer','Parent or guardian (if under 18)']:
        q.cell(1,3,lab+': name',True,SAGE); q.cell(4,12,None); q.nxt(30)
        q.cell(1,3,'Signature',True,SAGE); q.cell(4,8,None); q.cell(9,9,'Date',True,SAGE); q.cell(10,12,None); q.nxt(34)
    q.nxt(8); q.cell(1,12,'Give the customer a copy. Keep the signed original with page 1.',box=False,it=True); q.nxt(18); w.print_area=f'A1:L{q.r-1}'
    return wb,auto
def short():
    wb=Workbook(); ws=wb.active; ws.title='Service record'; page(ws,'Page 1 of 1'); p=P(ws,10); auto={}; top(p,auto)
    p.head('2. Equipment'); C=[(1,2),(3,5),(6,8),(9,10),(11,12)]
    p.row([(*c,t) for c,t in zip(C,['Item','Brand','Model','Size','Serial no.'])],b=True,fill=SAGE)
    p.cell(1,2,'{{item}}',True)
    for (a,b),x in zip(C[1:],'bmsn'): p.cell(a,b,'{{sk_%s}}'%x)
    p.nxt(18); p.cell(1,2,'Bindings',True); p.cell(3,12,'{{bindline}}'); p.nxt(18)
    work(p,3,auto)
    p.cell(1,2,'Board setup',True); p.cell(3,12,'{{board}}'); p.nxt(18)
    auto['notes']=[p.r,85,40]; p.cell(1,2,'Notes',True,SAGE); p.cell(3,12,'{{notes}}'); p.nxt(40)
    cert(p,4,auto); ws.print_area=f'A1:L{p.r-1}'; return wb,auto
def tohtml(wb,cls):
    out=[]
    for ws in wb.worksheets:
        spans={}; skip=set()
        for m in ws.merged_cells.ranges:
            spans[(m.min_row,m.min_col)]=m.max_col-m.min_col+1
            skip|={(m.min_row,c) for c in range(m.min_col+1,m.max_col+1)}
        last=ws.max_row; k=min(1,690/sum(ws.row_dimensions[r].height or 15 for r in range(1,last+1))); rows=[]
        for r in range(1,last+1):
            t=''
            for c in range(1,13):
                if (r,c) in skip or (ws is wb.worksheets[0] and r<=3 and c==2): continue
                if ws is wb.worksheets[0] and r<=3 and c==1:
                    if r==1: t+='<td colspan="2" rowspan="3"><img class="plogo" alt="TopSheetz"></td>'
                    continue
                x=ws.cell(r,c); st=[]
                if x.value is not None or x.border.left.style or x.fill.fill_type:
                    f=x.font; st=[f'font-size:{round((f.size or 9)*k,1)}pt',f'color:#{(f.color.rgb if f.color else "FF1F2A28")[-6:]}']
                    if f.bold: st.append('font-weight:700')
                    if f.italic: st.append('font-style:italic')
                    if x.alignment.horizontal=='center': st.append('text-align:center')
                    if x.fill.fill_type: st.append('background:#'+x.fill.fgColor.rgb[-6:])
                    if x.border.left.style: st.append('border:1px solid #9AA8A2')
                key=';'.join(st); cl=cls.setdefault(key,'x%d'%len(cls)) if st else ''
                v=html.escape(str(x.value)) if x.value is not None else ''
                sp=spans.get((r,c),1); t+=f'<td{" class="+cl if cl else ""}{f" colspan={sp}" if sp>1 else ""}>{v}</td>'
            rows.append(f'<tr style="height:{round((ws.row_dimensions[r].height or 15)*k,1)}pt">{t}</tr>')
        out.append('<table class="pg"><colgroup>'+'<col>'*12+'</colgroup>'+''.join(rows)+'</table>')
    return ''.join(out)
res={}; cls={}
for name,fn in (('full',full),('short',short)):
    wb,auto=fn(); wb.properties.creator='TopSheetz Bench'; wb.properties.title='TopSheetz service record'
    h=tohtml(wb,cls); b=io.BytesIO(); wb.save(b); z=zipfile.ZipFile(b); parts={}; media=None
    for n in z.namelist():
        if n.startswith('xl/media/'): media=n
        else: parts[n]=z.read(n).decode('utf8')
    res[name]={'parts':parts,'media':media,'auto':auto,'html':h}
res['css']=''.join(f'#printRoot .{v}{{{k}}}' for k,v in cls.items())
j=json.dumps(res,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
block='<script type="application/json" id="recForm">'+j+'</script>'
new,n=re.subn(r'<script type="application/json" id="recForm">.*?</script>',lambda m:block,s,flags=re.S); assert n==1,n
open(SRC,'w',encoding='utf8').write(new); print(len(j),'chars')
