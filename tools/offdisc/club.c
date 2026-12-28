/* SIRIUS's 3D club behind song select, in place of EMPRESS's rings. The player's PC makes the model (sirius_club.py); it
 * comes in the only model of the background's container (461), so in the space the game gives its own. The camera's way is
 * fixed, so the PC also says which triangles can be seen when; here they are moved, coloured flat and handed to the GS,
 * whose depth buffer the game leaves cleared for its own 3D. One picture for two frames, 30 a second as in the arcade. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
typedef unsigned long long u64;

#define CLUB_MAGIC 0x32424c43u          /* "CLB2" */
#define CLUB_TURNING 0x33424c43u        /* "CLB3": its parts turn on their own */
#define CLUB_HEAD 64                    /* the game's own header and a frame for its objects */
typedef struct {
    u32 magic, points, triangles, frames, span, room;   /* span: frames to a set of visible triangles; room: of the list */
    u32 at_points, at_triangles, at_colours, at_frames, at_sets, at_stamps, at_moved, at_list;
    float near_, depth;
    u32 clear, parts, step;                             /* the GS's test as the screen is cleared; what turns on its own; frames to a matrix */
} club_t;
typedef struct { u32 at, step; } turning_t;             /* at_frames of a CLB3: one a part, its rotations w x y z / 32767 every step frames; then the camera's matrices */
typedef struct { float x, y, z; } point_t;
typedef struct { u16 p[3], colour; } triangle_t;       /* colour: + PART * its part, + LIFTED for a part of a pattern, in front of what it is on */
#define LIFTED 0x8000
#define PART_BITS 10
#define PARTS 32
#define LIFT 3
typedef struct { u32 xy, z; } moved_t;                  /* as the GS takes them; z 0: out of the view, the triangle is to be cut */
typedef struct { float x, y, w; } corner_t;             /* x and y before they are divided by the depth, w */

#ifndef CLUB_TEST
#define club_model() (*(u8 *volatile *)0x78aec8)
#define club_unpacked() (*(volatile u32 *)0x78aba4)      /* the game's count of models; it gives the space before it fills it */
#define club_layer() (*(volatile s32 *)0x2ad048)        /* the one the game's 3D stands on: gp - 0x7ba8 */
#define club_order(layer) ((u32 *)(0x38d304+(layer)*16))
#define club_address(p) ((u32)(unsigned long)(p))
#define LOOP_PAD() __asm__ volatile("nop;nop;nop;nop;nop;nop")
static inline s32 club_int(float f)
{
    s32 i;
    __asm__("cvt.w.s %1,%1;mfc1 %0,%1":"=r"(i),"+f"(f));                /* the EE has no trunc.w.s */
    return i;
}
static inline s32 club_sign(float f)                    /* below 0, 0 or above; the EE lacks half of the comparisons */
{
    s32 i;
    __asm__("mfc1 %0,%1":"=r"(i):"f"(f));
    return i;
}
#endif
#define BELOW(a,b) (club_sign((a)-(b))<0)
#define LEFT 16000.f                    /* 1/16 pixel: what is cut off; the GS's space ends at 65535 */
#define RIGHT 49000.f
#define TOP 16000.f
#define BOTTOM 49000.f
#define SKY 0x140a02u                   /* beyond the walls */

static inline void club_corner(const float *m, const point_t *p, corner_t *out)
{
    out->x=m[0]*p->x+m[1]*p->y+m[2]*p->z+m[3];
    out->y=m[4]*p->x+m[5]*p->y+m[6]*p->z+m[7];
    out->w=m[8]*p->x+m[9]*p->y+m[10]*p->z+m[11];
}

static void club_move(const float *m, const point_t *p, const club_t *c, moved_t *out)
{
    corner_t at;
    club_corner(m,p,&at);
    float x=at.x,y=at.y,w=at.w;
    out->z=0;
    if (!BELOW(c->near_,w))return;
    float i=1.f/w;
    x*=i;y*=i;
    if (!BELOW(LEFT,x) || !BELOW(x,RIGHT) || !BELOW(TOP,y) || !BELOW(y,BOTTOM))return;
    out->xy=(u32)club_int(x)|(u32)club_int(y)<<16;
    out->z=(u32)club_int(c->depth*i)+1;
}

/* how far inside a side of the view: in front, left, right, top, bottom */
static float club_inside(const corner_t *p, u32 side, float near_)
{
    if (side==0)return p->w-near_;
    if (side==1)return p->x-LEFT*p->w;
    if (side==2)return RIGHT*p->w-p->x;
    if (side==3)return p->y-TOP*p->w;
    return BOTTOM*p->w-p->y;
}

/* a triangle that leaves the view: cut to it, as up to six triangles */
static u64 *club_cut(const float *m, const point_t *points, const u16 *p3, u32 colour, const club_t *c, u64 *out)
{
    corner_t poly[2][9];
    u32 n=3,from=0,side,i;
    u64 at[9][2];
    for (i=0;i<3;i++)club_corner(m,points+p3[i],poly[0]+i);
    for (side=0;side<5;side++) {
        const corner_t *in=poly[from];
        corner_t *to=poly[from^=1];
        u32 k=0;
        for (i=0;i<n;i++) {
            const corner_t *p=in+i,*q=in+(i+1<n?i+1:0);
            float pd=club_inside(p,side,c->near_),qd=club_inside(q,side,c->near_);
            u32 in_view=club_sign(pd)>0;
            if (in_view)to[k++]=*p;
            if (in_view!=(club_sign(qd)>0)) {
                float t=pd/(pd-qd);
                to[k].x=p->x+(q->x-p->x)*t;to[k].y=p->y+(q->y-p->y)*t;to[k++].w=p->w+(q->w-p->w)*t;
            }
        }
        if ((n=k)<3)return out;
    }
    for (i=0;i<n;i++) {
        float w=1.f/poly[from][i].w;
        at[i][0]=(u32)club_int(poly[from][i].x*w)|(u32)club_int(poly[from][i].y*w)<<16|(u64)(u32)(club_int(c->depth*w)+1)<<32;
    }
    for (i=1;i+1<n;i++) {
        out[0]=colour;out[1]=at[0][0];out[2]=at[i][0];out[3]=at[i+1][0];
        out+=4;
    }
    return out;
}

static float club_part(u32 frame, u32 step) {return (float)(s32)(frame%step)/(float)(s32)step;}

/* every part's matrix: the camera's with the part's rotation in it. Both are between two that the PC kept, the rotation on the
 * shortest way and at its full size: matrices between two would shrink what turns fast. */
static void club_turn(const u8 *model, const club_t *c, u32 frame, float *out)
{
    const u8 *base=model+c->at_frames;
    const turning_t *turning=(const turning_t *)base;
    const float *m;
    float camera[12],t=club_part(frame,c->step);
    u32 i,j,n;
    if (c->magic!=CLUB_TURNING) {
        m=(const float *)base+12*c->parts*(frame/c->step);
        for (n=12*c->parts;n--;) {*out++=*m++;LOOP_PAD();}
        return;
    }
    m=(const float *)(turning+c->parts)+12*(frame/c->step);
    for (i=0;i<12;i++) {camera[i]=m[i]+(m[12+i]-m[i])*t;LOOP_PAD();}
    for (n=0;n<c->parts;n++,turning++,out+=12) {
        const short *key=(const short *)(base+turning->at)+4*(frame/turning->step);
        float q[4],r[9],size=0.f,w,x,y,z;
        t=club_part(frame,turning->step);
        for (i=0;i<4;i++) {q[i]=(float)(s32)key[i]+((float)(s32)key[4+i]-(float)(s32)key[i])*t;size+=q[i]*q[i];LOOP_PAD();}
        size=2.f/size;w=q[0]*size;x=q[1]*size;y=q[2]*size;z=q[3]*size;
        r[0]=1.f-y*q[2]-z*q[3];r[1]=x*q[2]-z*q[0];r[2]=x*q[3]+y*q[0];
        r[3]=x*q[2]+z*q[0];r[4]=1.f-x*q[1]-z*q[3];r[5]=y*q[3]-w*q[1];
        r[6]=x*q[3]-y*q[0];r[7]=y*q[3]+w*q[1];r[8]=1.f-x*q[1]-y*q[2];
        for (i=0;i<12;i+=4) {
            for (j=0;j<3;j++) {out[i+j]=camera[i]*r[3*j]+camera[i+1]*r[3*j+1]+camera[i+2]*r[3*j+2];LOOP_PAD();}
            out[i+3]=camera[i+3];
            LOOP_PAD();
        }
    }
}

/* the frame's triangles as a GS list: [tag, clear, tag, triangles] */
static void club_build(u8 *model, const club_t *c, u32 frame)
{
    static const u64 before[]={
        0x1000000000008005ull,0xe,
        0,0x47,                                         /* TEST: the model's */
        6,0,(u64)1<<56|SKY,1,                           /* a sprite over the screen, as far as it goes */
        0x71006c00ull,5,0x8f009400ull,5,
    };
    u64 *list=(u64 *)(model+c->at_list),*out=list+2,*first,*end;
    float turned[12*PARTS];
    const point_t *points=(const point_t *)(model+c->at_points);
    const triangle_t *t=(const triangle_t *)(model+c->at_triangles);
    const u32 *colours=(const u32 *)(model+c->at_colours),words=(c->triangles+31)/32;
    const u32 *set=(const u32 *)(model+c->at_sets)+words*(frame/c->span);
    u16 *stamps=(u16 *)(model+c->at_stamps),stamp=(u16)(frame+1);
    moved_t *moved=(moved_t *)(model+c->at_moved);
    u32 i,k,count;
    for (i=0;i<sizeof before/sizeof *before;i++) {out[i]=before[i];LOOP_PAD();}
    out[2]=c->clear;out+=i;
    club_turn(model,c,frame,turned);
    out[0]=0x1000000000008003ull;out[1]=0xe;            /* depth again, and triangles, as opaque as their colours say */
    out[2]=0x50000;out[3]=0x47;out[4]=0x44;out[5]=0x42;out[6]=0x43;out[7]=0;
    first=out+8;out=first+2;
    end=(u64 *)(model+c->at_list+c->room)-4*8;
    for (i=0;i<words && out<end;i++,t+=32) {
        u32 bits=set[i];
        const triangle_t *q=t;
        for (;bits && out<end;bits>>=1,q++) {
            const moved_t *v[3];
            const float *m;
            u32 colour;
            if (!(bits&1)) {LOOP_PAD();continue;}
            m=turned+12*(q->colour>>PART_BITS&(PARTS-1));
            colour=colours[q->colour&((1<<PART_BITS)-1)];
            for (k=0;k<3;k++) {
                u32 p=q->p[k];
                if (stamps[p]!=stamp) {stamps[p]=stamp;club_move(m,points+p,c,moved+p);}
                v[k]=moved+p;
                LOOP_PAD();
            }
            if (v[0]->z && v[1]->z && v[2]->z) {
                u32 lift=q->colour&LIFTED?LIFT:0;
                out[0]=colour;
                for (k=0;k<3;k++) {out[1+k]=v[k]->xy|(u64)(v[k]->z+lift)<<32;LOOP_PAD();}
                out+=4;
            } else out=club_cut(m,points,q->p,colour,c,out);
        }
    }
    count=(u32)(out-first-2)/4;
    first[0]=0x4400000000008000ull|count;first[1]=0x5551;                       /* REGLIST: RGBAQ, XYZ2 three times */
    ((u32 *)list)[0]=0x20000000|(u32)(out-list-2)/2;                            /* a NEXT tag in the game's drawing order */
}

static u32 club_tick;
/* on a layer of the game's: whether the club was drawn */
u32 club_shown(s32 layer)
{
    u8 *model=club_model();
    const club_t *c=(const club_t *)(model+CLUB_HEAD);
    u32 *order,*list;
    if (!model || !club_unpacked() || (c->magic!=CLUB_MAGIC && c->magic!=CLUB_TURNING))return 0;
    list=(u32 *)(model+c->at_list);
    if (!list[0])club_tick=0;                           /* just loaded */
    if (!(club_tick&1))club_build(model,c,club_tick/2);
    if (++club_tick>=c->frames*2)club_tick=0;
    order=club_order(layer);
    list[1]=order[0];order[0]=club_address(list);
    return 1;
}

/* in place of 0x14abe0, the background's drawing */
u32 club_draw(void)
{
    return club_shown(club_layer());
}
