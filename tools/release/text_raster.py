"""Portable text rasterizer. Default profiles contain coverage/metrics, never fonts.

Python3.10+, standard library only; with numba beside it the two slowest loops are compiled, to the same pixels.
Font atlases are built by prepare_text_fonts.py.
"""
import base64
import json
import zlib
from pathlib import Path

LINES_NEAR = 16                   # of a capital's 192: how far a letter's edge may be from a line it stands on
MAX_PIXELS = 16 * 1024 * 1024
MAX_TEXT = 512
MAX_ATLAS = 256 * 1024 * 1024      # unpacked: 131 MB with every arcade title at once, a style needs about 40


def compiled():
    try:from arcade_data import compiled as there
    except ImportError:return None
    return there()


def inflate(data, limit):
    d = zlib.decompressobj()
    try:out = d.decompress(data, limit + 1)
    except zlib.error as e:raise ValueError('Invalid compressed glyph atlas') from e
    if len(out) > limit or not d.eof or d.unused_data or d.unconsumed_tail:
        raise ValueError('Invalid or oversized compressed glyph atlas')
    return out


class Mask:
    def __init__(self, w, h, pixels=None):
        if type(w) is not int or type(h) is not int or not 1 <= w <= 65536 or not 1 <= h <= 2048 or w*h > MAX_PIXELS:
            raise ValueError('Invalid text raster dimensions')
        self.w, self.h = w, h
        self.p = bytearray(w*h) if pixels is None else bytearray(pixels)
        if len(self.p) != w*h:
            raise ValueError('Invalid text raster length')

    def bbox(self):
        # Run zero scanning in the standard-library byte routines. This is the
        # same nonzero-pixel bounding box, without a Python loop over blank rows.
        binary=bytes(self.p).translate(bytes([0]+[1]*255))
        first,last=binary.find(b'\1'),binary.rfind(b'\1')
        if first<0:return None
        top,bottom=first//self.w,last//self.w+1
        left,right=self.w,0
        for y in range(top,bottom):
            lo,hi=y*self.w,(y+1)*self.w
            a,b=binary.find(b'\1',lo,hi),binary.rfind(b'\1',lo,hi)
            if a>=0:left=min(left,a-lo);right=max(right,b-lo+1)
        return left,top,right,bottom

    def crop(self, box):
        l,t,r,b = box
        if not 0 <= l < r <= self.w or not 0 <= t < b <= self.h:
            raise ValueError('Invalid text crop')
        return Mask(r-l,b-t,b''.join(self.p[y*self.w+l:y*self.w+r] for y in range(t,b)))

    def paste(self, other, x, y):
        fast=compiled()
        if fast:return fast.paste(fast.np.frombuffer(self.p,'u1'),self.w,self.h,fast.np.frombuffer(other.p,'u1'),other.w,other.h,x,y)
        for sy in range(max(0,-y),min(other.h,self.h-y)):
            for sx in range(max(0,-x),min(other.w,self.w-x)):
                a=(sy+y)*self.w+sx+x
                self.p[a]=max(self.p[a],other.p[sy*other.w+sx])

    def resize(self, w, h):
        """Separable integer area filter; stable across OS/Python builds."""
        if (w,h)==(self.w,self.h):return Mask(w,h,self.p)
        fast=compiled()
        if fast:return Mask(w,h,fast.area(fast.np.frombuffer(self.p,'u1'),self.w,self.h,w,h).tobytes())
        # Weights are integer overlaps of input/output cells on a common grid.
        def spans(src,dst):
            rows=[]
            for i in range(dst):
                lo,hi=i*src,(i+1)*src
                rows.append([(j,min(hi,(j+1)*dst)-max(lo,j*dst)) for j in range(lo//dst,(hi-1)//dst+1)])
            return rows
        xs,ys=spans(self.w,w),spans(self.h,h)
        out=Mask(w,h)
        # Do not round the horizontal pass: a single rounding at the end.
        rows={}
        for y,sp in enumerate(ys):
            for sy,_ in sp:
                if sy not in rows:
                    srcrow=self.p[sy*self.w:(sy+1)*self.w]
                    rows[sy]=[sum(srcrow[sx]*weight for sx,weight in row) for row in xs] if any(srcrow) else None
            active=[(rows[sy],weight)for sy,weight in sp if rows[sy] is not None]
            for x in range(w) if active else ():
                total=sum(row[x]*weight for row,weight in active)
                out.p[y*w+x]=(total+self.w*self.h//2)//(self.w*self.h)
            needed={sy for sy,_ in ys[y+1]} if y+1<h else set()
            rows={sy:r for sy,r in rows.items() if sy in needed}
        return out

    def dilate(self, radius=1):
        pad=bytes(radius);near=range(2*radius+1)
        rows=[bytes(self.w)]*radius
        for y in range(self.h):
            row=pad+bytes(self.p[y*self.w:(y+1)*self.w])+pad
            rows.append(bytes(map(max,*(row[k:k+self.w]for k in near)))if any(row)else bytes(self.w))
        rows+=[bytes(self.w)]*radius
        return Mask(self.w,self.h,b''.join(bytes(map(max,*rows[y:y+2*radius+1]))for y in range(self.h)))


class Atlas:
    def __init__(self, data):
        if data[:4]!=b'MGA1' or len(data)>32*1024*1024:
            raise ValueError('Invalid font atlas')
        self.info=json.loads(inflate(data[4:],MAX_ATLAS))
        if self.info.get('format')!=1 or self.info.get('cap')!=192:
            raise ValueError('Unsupported font atlas')
        self.roles=self.info['roles'];self.cache={};self.scaled={};self.lined={}

    @classmethod
    def load(cls,path):return cls(Path(path).read_bytes())

    def glyph(self,role,ch):
        key=role,ch
        if key not in self.cache:
            try:g=self.info['glyphs'][self.roles[role]['glyphs'][ch]]
            except KeyError:raise ValueError(f'Missing glyph U+{ord(ch):04X} {ch!r} in role {role}') from None
            w,h=g['size'];raw=base64.b64decode(g['pixels'],validate=True)
            if len(raw)!=w*h or not 0<w<=1024 or not 0<h<=1024:raise ValueError('Invalid glyph geometry')
            self.cache[key]=(g,Mask(w,h,raw))
        return self.cache[key]

    def even(self,role,ch,scale,grid):
        """A Latin letter's rows with its top and bottom on whole output pixels, round ones as high as flat ones, and
        where they go: (glyph, rows of its mask, first row, height), at 4x."""
        key=role,ch,scale,grid
        if key not in self.lined:
            g,m=self.glyph(role,ch)
            box=Mask(m.w,m.h,bytes(255 if v>127 else 0 for v in m.p)).bbox() or m.bbox()
            if box is None:self.lined[key]=g,m,0,1,0
            else:
                lines=[0,192]
                if 'x' in self.roles[role]['glyphs'] and ch!='x':
                    lines.append(self.even(role,'x',scale,grid)[4])
                edges=[]
                for v in(box[1]+g['offset'][1],box[3]+g['offset'][1]):
                    line=min(lines,key=lambda n:abs(n-v));edges.append(line if abs(line-v)<=LINES_NEAR else v)
                first,last=(round(v*scale/grid)*grid for v in edges)
                self.lined[key]=g,m.crop((0,box[1],m.w,box[3])),first,max(grid,last-first),edges[0]
        return self.lined[key]

    def coverage(self,text,role,cap,top,height,bold=0,pad=16,even=0):
        if not isinstance(text,str) or len(text)>MAX_TEXT or any(ord(ch)<32 for ch in text):
            raise ValueError('Text must be a single printable line of at most512 characters')
        if not 1<=cap<=256 or not 0<=bold<=4:raise ValueError('Invalid cap height/stroke')
        r=self.roles[role];scale=cap/192;cursor=pad+bold;placed=[];previous=''
        for ch in text:
            g,m=self.glyph(role,ch)
            if previous:cursor+=r.get('kern',{}).get(previous+ch,0)*scale/64
            placed.append((g,m,cursor,ch));cursor+=g['advance']*scale/64;previous=ch
        width=max(1,round(cursor+pad+bold))
        for g,m,x,_ in placed:width=max(width,round(x+(g['offset'][0]+m.w)*scale)+pad+bold)
        canvas=Mask(width,height)
        for g,m,x,ch in placed:
            # Glyph masks are immutable while compositing; reuse exact scaled bytes.
            line=even and self.even(role,ch,scale,even) if ch<'\u0250' else None
            if line:_,m,first,high,_=line
            key=(id(m),cap,bold)
            if key not in self.scaled:
                rendered=m.resize(max(1,round(m.w*scale)),high if line else max(1,round(m.h*scale)))
                self.scaled[key]=rendered.dilate(bold) if bold else rendered
            m=self.scaled[key]
            left=round(x+g['offset'][0]*scale)
            canvas.paste(m,left+self.sharpest(m,left,even) if line else left,top+first if line else round(top+g['offset'][1]*scale))
        return canvas

    def sharpest(self,m,left,grid):
        """How far to move a letter (less than half an output pixel) so that its stems fall on whole pixels as far as they can:
        where the columns of the output would hold the most ink unshared, as a hinted font's do."""
        key=id(m),left%grid,grid
        if key not in self.scaled:
            columns=[sum(m.p[x::m.w]) for x in range(m.w)]
            def ink(shift):
                bins={}
                for x,v in enumerate(columns):bins[(left+shift+x)//grid]=bins.get((left+shift+x)//grid,0)+v
                return sum(v*v for v in bins.values())
            self.scaled[key]=max(range(-(grid//2)+1,grid//2+1),key=lambda shift:(ink(shift),-abs(shift)))
        return self.scaled[key]


def split_title(text):
    cuts=[i for i,c in enumerate(text) if c in '（([〜~-' and i] or [i for i,c in enumerate(text) if c==' ' and i]
    if not cuts:cuts=[max(1,len(text)//2)]
    cut=min(cuts,key=lambda i:abs(i-len(text)/2))
    return text[:cut].strip(),text[cut:].strip()


def fitted(atlas,text,role,top,bottom,height,width,bold=0,xscale=1.0,condensed=None,even=False):
    """Supersample4x; fit actual ink to protect descenders, accents and outline. condensed: the scale of a text too wide
    for the slot. even: Latin letters stand on whole pixels."""
    if not 3<=width<=640 or not 3<=height<=384 or not 0<=top<=bottom<height:
        raise ValueError('Invalid text slot')
    cap=bottom-top+1
    grow=0 if even else bold
    im=atlas.coverage(text,role,cap*4-2*grow,top*4+grow,(height+cap*2)*4,bold,even=4*even)
    box=im.bbox()
    if box is None:return Mask(1,height)
    if even:box=(box[0]-box[0]%4,*box[1:])               # the letters keep their places on the pixels
    # Keep one full output pixel free for the outline at every edge.
    ink=im.crop(box)
    fit_h=min(ink.h,(height-2)*4)
    fit_w=max(1,round(ink.w*xscale));limit=(width-4)*4
    if fit_w>limit:fit_w=min(round(fit_w*(condensed or 1)),limit)
    ink=ink.resize(fit_w,fit_h)
    out=Mask(fit_w+8,height*4)
    y=box[1] if box[1]>=4 and box[3]<=(height-1)*4 else 4
    out.paste(ink,4,y)
    return out.resize(max(1,(out.w+3)//4),height)


def card_image(atlas,texts):
    if set(texts)!={'title','genre','artist'}:raise ValueError('Card requires title, genre and artist')
    out=Mask(384,384)
    for key,role,top,bottom,bold,xs in (
        ('genre','card_genre',52,67,0,1.0),('title','large_title',87,135,1,1.05),('artist','card_artist',229,242,1,1.0)):
        text=texts[key];lines=[(text,top,bottom)]
        # Width measured before fitting, including the chosen font's kerning.
        natural=atlas.coverage(text,role,(bottom-top+1)*4,0,512)
        box=natural.bbox()
        if key=='title' and box and (box[2]-box[0])*xs/4>1.8*290:
            a,b=split_title(text);half=(bottom-top+1-4)//2
            lines=[(a,top,top+half-1),(b,bottom-half+1,bottom)]
        for line,t,b in lines:
            m=fitted(atlas,line,role,t,b,384,290,bold,xs)
            out.paste(m,round(149-m.w/2),0)
    return out
