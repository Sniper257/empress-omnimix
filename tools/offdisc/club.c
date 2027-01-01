/* SIRIUS's 3D club behind song select, in place of EMPRESS's rings. The player's PC makes the model (sirius_club.py); it
 * comes in the only model of the background's container (461), so in the space the game gives its own. The camera's way is
 * fixed, so the PC also says which triangles can be seen when; here they are moved, coloured flat and handed to the GS,
 * whose depth buffer the game leaves cleared for its own 3D. One picture for two frames, 30 a second as in the arcade: its
 * points are moved in the frame before it is due, its list is written in the one that shows it. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
typedef unsigned long long u64;

#define CLUB_MAGIC 0x35424c43u          /* "CLB5" */
#define CLUB_TURNING 0x36424c43u        /* "CLB6": its parts turn on their own */
#define CLUB_ROTATION 0x37424c43u       /* "CLB7": PARALLEL ROTATION's (sirius_rotation.py): its last parts are the songs' gems */
#define CLUB_TEXTURED 0x38424c43u       /* "CLB8": Resort Anthem's sea (resort_globe.py): its corners are lit as they turn, and there are pictures with light */
#define CLUB_HEAD 64                    /* the game's own header and a frame for its objects */
typedef struct {
    u32 magic, points, quads, frames, span, room;       /* span: frames to a set of visible quads; room: of the list */
    u32 at_points, at_quads, at_colours, at_frames, at_sets, at_point_sets, at_moved, at_list;
    float near_, depth;
    u32 clear, parts, step;                             /* the GS's test as the screen is cleared; what turns on its own; frames to a matrix */
    u32 solid, at_faces;                                /* CLB7: 32 quads each that are not see-through, the first ones; the gems' faces, CLB8's lit_t */
    u32 at_parts, prim;                                 /* where every part's points begin, in 32s, and the end; the GS's, blending only where it is needed */
} club_t;
typedef struct { u32 at, step; } turning_t;             /* at_frames of a CLB6: one a part, its rotations w x y z / 32767 every step frames; then the camera's matrices */
typedef struct { float x, y, z; } point_t;
typedef struct { u16 p[4], colour; } quad_t;           /* two triangles, 0 1 2 and 1 2 3, or one: 2 again. colour: + PART * its part, + LIFTED for a part of a pattern, in front of what it is on */
#define LIFTED 0x8000
#define PART_BITS 10
#define PARTS 32
#define LIFT 3
typedef struct { u32 xy, z; } moved_t;                  /* as the GS takes them; over z's DEPTH_BITS the sides of the screen it is beyond */
#define DEPTH_BITS 16
#define SEEN ((1u<<DEPTH_BITS)-1)
#define BEYOND(side) (1u<<(DEPTH_BITS+(side)))
enum { BEHIND, LEFT, RIGHT, TOP, BOTTOM, SIDES, FAR = SIDES };  /* FAR: a triangle with it is cut to the screen */
typedef struct { float x, y, w, s, t; } corner_t;       /* x and y before they are divided by the depth, w; the place in a picture */
#define CUT 9                           /* corners of what has four, cut at the five sides of the view */
typedef struct { float x, y, z; u32 colour; } shade_t;  /* a colour of the palette and which way the corners that have it look */
typedef struct { struct { float x, y, z, s, t; } corner[4]; u32 part, colour, sprite, unused; u64 clamp; } picture_t;   /* a picture that is added to what is there; sprite: the game's number of its sheet */
typedef struct { float light[3]; u32 shades, pictures, unused; } lit_t;    /* light: to where it is, as the camera's rows; then the shades, the pictures, by their sheets, and each point's shade, 16 bits */
#define SHEETS 2

#ifndef CLUB_TEST
#define club_model() (*(u8 *volatile *)0x78aec8)
#define club_unpacked() (*(volatile u32 *)0x78aba4)      /* the game's count of models; it gives the space before it fills it */
#define club_layer() (*(volatile s32 *)0x2ad048)        /* the one the game's 3D stands on: gp - 0x7ba8 */
#define club_order(layer) ((u32 *)(0x38d304+(layer)*16))
#define club_address(p) ((u32)(unsigned long)(p))
/* a sprite's sheet in the GS's memory, sent there if it is not: its TEX0 */
static u64 club_texture(u32 sprite)
{
    ((void (*)(u32))0x136620)(sprite);
    return *(volatile u64 *)(0x38d9b0+0x18*((s32 (*)(u32))0x134030)(sprite));
}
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
static inline u32 club_lowest(u32 bits)                 /* the number of the lowest bit that is set */
{
    register u32 below __asm__("$2")=(bits&-bits)-1,zeros __asm__("$3");
    __asm__(".word 0x70401804":"=r"(zeros):"r"(below));                 /* plzcw $3,$2: the zeros in front, less one */
    return 31-zeros;
}
#else
#define club_lowest(bits) ((u32)__builtin_ctz(bits))
#define club_texture(sprite) ((u64)(sprite))
#endif
#define BELOW(a,b) (club_sign((a)-(b))<0)
#define X0 0x6bf0                       /* the screen in the GS's space and a pixel around it, 1/16 pixel each */
#define X1 0x9410
#define Y0 0x70f0
#define Y1 0x8f10
#define SPARE 0x1800                    /* how far over it a point may be: the GS spends time on what it does not show */
#define SKY 0x140a02u                   /* beyond the walls */

/* PARALLEL ROTATION: three gems on a ring, one a song, and a red one over them for the secret song. Every way is the arcade's:
 * 1 the red one stays out of sight, 2 it comes; 3 the ring turns on to the next song, 4 back; 5 up to the secret song, 6 down */
enum { GEMS = 4, RED = 3, WAIT = 1, COME, NEXT, BACK, UP, DOWN };
#define TURN 0x10000                    /* once round */
#define THIRD (TURN/3.f)
#define TILTS 8                         /* the camera's matrices, from low to high */
typedef struct { float wave[257]; point_t middle; float around; point_t normal[20]; float grey[20]; } gems_t;   /* a sine; the ring; a gem's faces, those of the three and the red one's in the palette first */
static struct { u32 way, at, spin; float turn, up, high; point_t place[GEMS]; u32 angle[GEMS]; } rotation;
void rotation_go(u32 way) { rotation.way=way;rotation.at=0; }
static float club_sine(const gems_t *g, u32 angle)
{
    const float *w=g->wave+(angle>>8&255);
    return w[0]+(w[1]-w[0])*(float)(s32)(angle&255)*(1.f/256);
}
#define club_cosine(g,angle) club_sine(g,(angle)+TURN/4)
/* two frames of the game on */
static void rotation_step(const gems_t *g)
{
    u32 n=rotation.at+1,last=rotation.way<NEXT?50:15,i;
    float sine=club_sine(g,(n<last?n:last)*(TURN/4)/15);
    if (rotation.way==WAIT)rotation.high=1.f;
    else if (rotation.way==COME)rotation.high=.2f*club_cosine(g,(n<last?n:last)*(TURN*3/4)/50);
    else if (rotation.way==NEXT)rotation.turn=THIRD*sine;
    else if (rotation.way==BACK)rotation.turn=-THIRD*sine;
    else if (rotation.way==UP)rotation.up=sine*TILTS;
    else if (rotation.way==DOWN)rotation.up=club_cosine(g,(n<last?n:last)*(TURN/4)/15)*TILTS;
    if (rotation.way && (n>=last || rotation.way==WAIT)) {
        if (rotation.way==UP || rotation.way==DOWN)rotation.up=rotation.way==UP?TILTS:0.f;
        else if (rotation.way>COME)rotation.turn=0.f;                                   /* the gems are alike */
        rotation.way=0;
    }
    rotation.at+=2;rotation.spin+=2;
    for (i=0;i<GEMS;i++) {
        u32 angle=(u32)club_int(rotation.turn+(float)(s32)i*THIRD+TURN*2.f);
        rotation.place[i]=g->middle;
        if (i==RED)rotation.place[i].y+=.48f+rotation.high;
        else {rotation.place[i].x+=g->around*club_cosine(g,angle);rotation.place[i].z+=g->around*club_sine(g,angle);}
        rotation.angle[i]=rotation.spin*(i==RED?334:3338)>>4;                           /* 1/500 and 1/50 a frame */
        LOOP_PAD();
    }
}

static inline void club_corner(const float *m, const point_t *p, corner_t *out)
{
#ifdef CLUB_TEST
    out->x=m[0]*p->x+m[1]*p->y+m[2]*p->z+m[3];
    out->y=m[4]*p->x+m[5]*p->y+m[6]*p->z+m[7];
    out->w=m[8]*p->x+m[9]*p->y+m[10]*p->z+m[11];
#else
    /* the EE adds up products in its accumulator, one a cycle: mula.s, madda.s twice, madd.s */
    register float x __asm__("$f0")=p->x,y __asm__("$f1")=p->y,z __asm__("$f2")=p->z,one __asm__("$f3")=1.f;
    register float a0 __asm__("$f4")=m[0],a1 __asm__("$f5")=m[1],a2 __asm__("$f6")=m[2],a3 __asm__("$f7")=m[3];
    register float b0 __asm__("$f8")=m[4],b1 __asm__("$f9")=m[5],b2 __asm__("$f10")=m[6],b3 __asm__("$f11")=m[7];
    register float c0 __asm__("$f12")=m[8],c1 __asm__("$f13")=m[9],c2 __asm__("$f14")=m[10],c3 __asm__("$f15")=m[11];
    register float to_x __asm__("$f16"),to_y __asm__("$f17"),to_w __asm__("$f18");
    __asm__(".word 0x4600201a,0x4601281e,0x4602301e,0x46033c1c,"
                  "0x4600401a,0x4601481e,0x4602501e,0x46035c5c,"
                  "0x4600601a,0x4601681e,0x4602701e,0x46037c9c"
        :"=f"(to_x),"=f"(to_y),"=f"(to_w)
        :"f"(x),"f"(y),"f"(z),"f"(one),"f"(a0),"f"(a1),"f"(a2),"f"(a3),"f"(b0),"f"(b1),"f"(b2),"f"(b3),"f"(c0),"f"(c1),"f"(c2),"f"(c3));
    out->x=to_x;out->y=to_y;out->w=to_w;
#endif
}

static inline void club_move(const float *m, const point_t *p, float near_, float depth, moved_t *out)
{
    corner_t at;
    u32 beyond=0;
    club_corner(m,p,&at);
    if (BELOW(near_,at.w)) {
        float i=1.f/at.w;
        s32 x=club_int(at.x*i),y=club_int(at.y*i);
        if ((u32)(x-X0)>X1-X0 || (u32)(y-Y0)>Y1-Y0) {
            beyond=(x<X0?BEYOND(LEFT):0)|(x>X1?BEYOND(RIGHT):0)|(y<Y0?BEYOND(TOP):0)|(y>Y1?BEYOND(BOTTOM):0);
            if (x<X0-SPARE || x>X1+SPARE || y<Y0-SPARE || y>Y1+SPARE)beyond|=BEYOND(FAR);
        }
        out->xy=(u32)x|(u32)y<<16;
        beyond|=(u32)club_int(depth*i)+1;
    } else beyond=BEYOND(FAR)|BEYOND(BEHIND)|
        (BELOW(at.x,X0*at.w)?BEYOND(LEFT):0)|(BELOW(X1*at.w,at.x)?BEYOND(RIGHT):0)|
        (BELOW(at.y,Y0*at.w)?BEYOND(TOP):0)|(BELOW(Y1*at.w,at.y)?BEYOND(BOTTOM):0);
    out->z=beyond;
}

/* how far inside a side of the view */
static float club_inside(const corner_t *p, u32 side, float near_)
{
    if (side==BEHIND)return p->w-near_;
    if (side==LEFT)return p->x-X0*p->w;
    if (side==RIGHT)return X1*p->w-p->x;
    if (side==TOP)return p->y-Y0*p->w;
    return Y1*p->w-p->y;
}

/* the GS list's quads: a strip each, whose first two points draw nothing yet */
#define CLUB_QUAD 5
static inline u64 *club_quad(u64 *out, u32 colour, u64 a, u64 b, u64 c, u64 d)
{
    out[0]=colour;out[1]=a;out[2]=b;out[3]=c;out[4]=d;
    return out+CLUB_QUAD;
}

/* cuts a polygon of n corners on the sides `beyond`: which of the two has it then, n: its corners, less than 3 if nothing is left */
static const corner_t *club_cut(corner_t poly[2][CUT], u32 *n, u32 beyond, float near_)
{
    u32 from=0,side,i;
    for (side=0;side<SIDES;side++) {
        if (!(beyond&BEYOND(side)))continue;
        const corner_t *in=poly[from];
        corner_t *to=poly[from^=1];
        u32 k=0;
        for (i=0;i<*n;i++) {
            const corner_t *p=in+i,*q=in+(i+1<*n?i+1:0);
            float pd=club_inside(p,side,near_),qd=club_inside(q,side,near_);
            u32 in_view=club_sign(pd)>0;
            if (in_view)to[k++]=*p;
            if (in_view!=(club_sign(qd)>0)) {
                float t=pd/(pd-qd);
                to[k].x=p->x+(q->x-p->x)*t;to[k].y=p->y+(q->y-p->y)*t;to[k].w=p->w+(q->w-p->w)*t;
                to[k].s=p->s+(q->s-p->s)*t;to[k++].t=p->t+(q->t-p->t)*t;
            }
        }
        if ((*n=k)<3)break;
    }
    return poly[from];
}

/* a corner in the view as the GS takes it; i: 1 / w */
static u64 club_place(const corner_t *p, float i, float depth)
{
    return (u32)club_int(p->x*i)|(u32)club_int(p->y*i)<<16|(u64)(u32)(club_int(depth*i)+1)<<32;
}

/* a triangle that leaves the view on the sides `beyond`, as up to three quads */
static u64 *club_triangle(const float *m, const point_t *points, const u16 *p3, u32 colour, u32 beyond, const club_t *c, u64 *out)
{
    corner_t poly[2][CUT];
    const corner_t *left;
    u32 n=3,i;
    u64 at[CUT];
    for (i=0;i<3;i++) {club_corner(m,points+p3[i],poly[0]+i);poly[0][i].s=poly[0][i].t=0.f;}
    left=club_cut(poly,&n,beyond,c->near_);
    if (n<3)return out;
    for (i=0;i<n;i++)at[i]=club_place(left+i,1.f/left[i].w,c->depth);
    for (i=1;i+1<n;i+=2)out=club_quad(out,colour,at[i],at[0],at[i+1],at[i+2<n?i+2:i+1]);
    return out;
}

static float club_part(u32 frame, u32 step) {return (float)(s32)(frame%step)/(float)(s32)step;}

static void club_gems(const gems_t *g, const float *camera, float *out)
{
    u32 n,i;
    for (n=0;n<GEMS;n++) {
        const point_t *p=rotation.place+n;
        float cosine=club_cosine(g,rotation.angle[n]),sine=club_sine(g,rotation.angle[n]);
        for (i=0;i<12;i+=4,out+=4) {
            const float *m=camera+i;
            out[0]=m[0]*cosine-m[2]*sine;out[1]=m[1];out[2]=m[0]*sine+m[2]*cosine;
            out[3]=m[3]+m[0]*p->x+m[1]*p->y+m[2]*p->z;
            LOOP_PAD();
        }
    }
}
/* the light on the gems' faces, from the right, above and in front, as their colours */
static void club_light(const gems_t *g, u32 *colours)
{
    u32 n,i;
    for (n=0;n<GEMS;n+=RED) {
        float cosine=club_cosine(g,rotation.angle[n]),sine=club_sine(g,rotation.angle[n]);
        for (i=0;i<20;i++) {
            const point_t *p=g->normal+i;
            float light=(p->x*(cosine+sine)+p->y+p->z*(sine-cosine))*g->grey[i];        /* turned, to (1, 1, -1) */
            u32 grey=BELOW(0.f,light)?(u32)club_int(light):0;
            *colours++=grey*0x10101|0x80000000;
            LOOP_PAD();
        }
    }
}

/* every part's matrix: the camera's with the part's rotation in it. Both are between two that the PC kept, the rotation on the
 * shortest way and at its full size: matrices between two would shrink what turns fast. */
static void club_turn(const u8 *model, const club_t *c, u32 frame, float *out)
{
    const u8 *base=model+c->at_frames;
    const turning_t *turning=(const turning_t *)base;
    const float *m;
    float camera[12],t=club_part(frame,c->step);
    u32 i,j,n;
    if (c->magic==CLUB_MAGIC) {
        m=(const float *)base+12*c->parts*(frame/c->step);
        for (n=12*c->parts;n--;) {*out++=*m++;LOOP_PAD();}
        return;
    }
    if (c->magic==CLUB_ROTATION) {
        u32 tilt=(u32)club_int(rotation.up);
        if (tilt>TILTS-1)tilt=TILTS-1;
        m=(const float *)(turning+c->parts)+12*tilt;t=rotation.up-(float)(s32)tilt;
    } else m=(const float *)(turning+c->parts)+12*(frame/c->step);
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
    if (c->magic==CLUB_ROTATION)club_gems((const gems_t *)(model+c->at_faces),camera,out-12*GEMS);
}

/* what a frame shows of the model: its quads and its points, a bit each, and the points as they will be seen */
typedef struct {
    float turned[12*PARTS];
    const point_t *points;
    const quad_t *quads;
    const u32 *set, *point_set, *parts;
    moved_t *moved;
    u32 words;
} view_t;
static void club_view(u8 *model, const club_t *c, u32 frame, view_t *v)
{
    u32 set=frame/c->span;
    v->points=(const point_t *)(model+c->at_points);
    v->quads=(const quad_t *)(model+c->at_quads);
    v->words=(c->quads+31)/32;
    v->set=(const u32 *)(model+c->at_sets)+v->words*set;
    v->parts=(const u32 *)(model+c->at_parts);
    v->point_set=(const u32 *)(model+c->at_point_sets)+v->parts[c->parts]*set;
    v->moved=(moved_t *)(model+c->at_moved);
    club_turn(model,c,frame,v->turned);
}
#define PART_OF(t) ((t)->colour>>PART_BITS&(PARTS-1))

/* moves all that a frame shows */
static void club_points(const club_t *c, const view_t *v)
{
    float near_=c->near_,depth=c->depth;
    u32 part,i,k,bits;
    for (part=0;part<c->parts;part++) {
        float m[12];
        const point_t *points=v->points;
        moved_t *moved=v->moved;
        for (k=0;k<12;k++) {m[k]=v->turned[12*part+k];LOOP_PAD();}
        for (i=v->parts[part];i<v->parts[part+1];i++) {
            for (bits=v->point_set[i];bits;bits&=bits-1) {
                k=32*i+club_lowest(bits);
                club_move(m,points+k,near_,depth,moved+k);
            }
            LOOP_PAD();
        }
    }
}

#define PLACE(p) ((p)->xy|(u64)((p)->z&SEEN)<<32)
/* the light on every colour: it stands still, what turns is the first part */
static void club_shade(const lit_t *lit, const float *turned, u32 *colours)
{
    const shade_t *p=(const shade_t *)(lit+1);
    float light[3];
    u32 i;
    for (i=0;i<3;i++) {light[i]=256.f*(lit->light[0]*turned[i]+lit->light[1]*turned[4+i]+lit->light[2]*turned[8+i]);LOOP_PAD();}
    for (i=lit->shades;i--;p++) {
        float bright=p->x*light[0]+p->y*light[1]+p->z*light[2];
        u32 l=BELOW(0.f,bright)?(u32)club_int(bright):0;
        *colours++=((p->colour&0xff00ff)*l>>8&0xff00ff)|((p->colour&0xff00)*l>>8&0xff00)|0x80000000;
        LOOP_PAD();
    }
}

/* triangles whose corners have colours of their own; one beside the screen, or that leaves the space around it, is left out */
static u64 *club_smooth(const lit_t *lit, const u32 *colours, const view_t *v, u64 *out)
{
    const quad_t *t=v->quads;
    const moved_t *moved=v->moved;
    const u16 *shade=(const u16 *)((const picture_t *)((const shade_t *)(lit+1)+lit->shades)+lit->pictures);
    u64 *first=out;
    u32 i,bits;
    out+=2;
    for (i=0;i<v->words;i++,t+=32) {
        for (bits=v->set[i];bits;bits&=bits-1) {
            const u16 *p=t[club_lowest(bits)].p;
            const moved_t *a=moved+p[0],*b=moved+p[1],*d=moved+p[2];
            if (!((a->z|b->z|d->z)&BEYOND(FAR)) && !(a->z&b->z&d->z&~SEEN)) {
                out[0]=colours[shade[p[0]]];out[1]=PLACE(a);
                out[2]=colours[shade[p[1]]];out[3]=PLACE(b);
                out[4]=colours[shade[p[2]]];out[5]=PLACE(d);
                out+=6;
            }
            LOOP_PAD();
        }
        LOOP_PAD();
    }
    first[0]=0x6405c00000008000ull|(u32)(out-first-2)/6;first[1]=0x515151;      /* REGLIST: RGBAQ, XYZ2 three times, smooth */
    return out;
}

/* the pictures, over the triangles and as far as those do not hide them; where the TEX0 of the sheets stand in the list */
static struct { u32 sprite, unused; u64 *tex0; } club_sheet[SHEETS];
static u64 *club_pictures(const lit_t *lit, const club_t *c, const view_t *v, u64 *out)
{
    static const u64 before[]={
        0x1000000000000004ull,0xe,
        0x51001,0x47,0x48,0x42,0x60,0x14,0,0x3f,        /* TEST: the depth stays as it is; light added; between the picture's points; the pictures are new */
    },after[]={
        0x1000000000008004ull,0xe,
        0x50000,0x47,0x44,0x42,1,0x14,5,8,              /* as the game's own drawing has it */
    };
    const picture_t *p=(const picture_t *)((const shade_t *)(lit+1)+lit->shades);
    u32 i,k,n,sheets=0;
    for (i=0;i<SHEETS;i++) {club_sheet[i].sprite=0;LOOP_PAD();}
    for (i=0;i<sizeof before/sizeof *before;i++) {*out++=before[i];LOOP_PAD();}
    for (k=0;k<lit->pictures;k++,p++) {
        corner_t poly[2][CUT];
        const corner_t *left;
        for (i=0;i<4;i++) {
            club_corner(v->turned+12*p->part,(const point_t *)(const void *)(p->corner+i),poly[0]+i);
            poly[0][i].s=p->corner[i].s;poly[0][i].t=p->corner[i].t;
        }
        n=4;
        left=club_cut(poly,&n,BEYOND(SIDES)-BEYOND(0),c->near_);
        if (n<3)continue;
        if (!sheets || club_sheet[sheets-1].sprite!=p->sprite) {
            out[0]=0x1000000000000001ull;out[1]=0xe;out[2]=0;out[3]=6;
            club_sheet[sheets].sprite=p->sprite;club_sheet[sheets++].tex0=out+2;
            out+=4;
        }
        out[0]=0x1000000000000001ull;out[1]=0xe;out[2]=p->clamp;out[3]=8;
        out[4]=0x342ac00000000000ull|n;out[5]=0x512;                            /* REGLIST: ST, RGBAQ, XYZ2, a fan */
        for (i=0,out+=6;i<n;i++,out+=3) {
            float w=1.f/left[i].w;
            ((float *)out)[0]=left[i].s*w;((float *)out)[1]=left[i].t*w;
            ((u32 *)out)[2]=p->colour;((float *)out)[3]=w;
            out[2]=club_place(left+i,w,c->depth);
        }
        if (n&1)*out++=0;
    }
    for (i=0;i<sizeof after/sizeof *after;i++) {*out++=after[i];LOOP_PAD();}
    return out;
}
/* every frame: the game may have given their room away since */
static void club_textures(void)
{
    u32 i,k;
    for (k=0;k<2;k++)for (i=0;i<SHEETS;i++) {           /* twice: the second may take the first one's */
        if (club_sheet[i].sprite)*club_sheet[i].tex0=club_texture(club_sheet[i].sprite);
        LOOP_PAD();
    }
}

static u64 *club_closed(u64 *first, u64 *out)
{
    first[0]=0x5400000000008000ull|(u32)(out-first-2)/CLUB_QUAD;first[1]=0x55dd1;       /* REGLIST: RGBAQ, XYZ3 twice, XYZ2 twice */
    if ((out-first)&1)*out++=0;
    return out;
}
static void club_ended(u64 *list, const u64 *out)
{
    ((u32 *)list)[0]=0x20000000|(u32)(out-list-2)/2;                            /* a NEXT tag in the game's drawing order */
}
#define LIFTED_PLACE(p) (PLACE(p)+((u64)lift<<32))
/* the frame's quads, their points moved, as a GS list: [tag, clear, tag, quads] */
static void club_build(u8 *model, const club_t *c, const view_t *v)
{
    static const u64 before[]={
        0x1000000000008005ull,0xe,
        0,0x47,                                         /* TEST: the model's */
        6,0,(u64)1<<56|SKY,1,                           /* a sprite over the screen, as far as it goes */
        0x71006c00ull,5,0x8f009400ull,5,
    };
    u64 *list=(u64 *)(model+c->at_list),*out=list+2,*first,*end;
    const quad_t *t=v->quads;
    const moved_t *moved=v->moved;
    const u32 *colours=(const u32 *)(model+c->at_colours);
    u32 i,bits;
    for (i=0;i<sizeof before/sizeof *before;i++) {out[i]=before[i];LOOP_PAD();}
    out[2]=c->clear;
    if (c->magic==CLUB_TEXTURED)out[6]=(u64)1<<56;      /* black: light is added to it */
    out+=i;
    out[0]=0x1000000000008003ull;out[1]=0xe;            /* depth again, and strips, as opaque as their colours say */
    out[2]=0x50000;out[3]=0x47;out[4]=0x44;out[5]=0x42;out[6]=c->prim;out[7]=0;
    out+=8;
    if (c->magic==CLUB_TEXTURED) {
        const lit_t *lit=(const lit_t *)(model+c->at_faces);
        club_ended(list,club_pictures(lit,c,v,club_smooth(lit,colours,v,out)));
        return;
    }
    first=out;out=first+2;
    end=(u64 *)(model+c->at_list+c->room)-6*CLUB_QUAD-2;
    for (i=0;i<v->words && out<end;i++,t+=32) {
        if (c->solid && i==c->solid) {                  /* from here on light, added to what is there */
            out=club_closed(first,out);
            out[0]=0x1000000000008001ull;out[1]=0xe;out[2]=0x48;out[3]=0x42;
            first=out+4;out=first+2;
        }
        for (bits=v->set[i];bits && out<end;bits&=bits-1) {
            const quad_t *q=t+club_lowest(bits);
            const moved_t *a=moved+q->p[0],*b=moved+q->p[1],*d=moved+q->p[2],*e=moved+q->p[3];
            u32 any=(a->z|b->z|d->z|e->z)&~SEEN,colour,lift;
            if (a->z&b->z&d->z&e->z&(BEYOND(SIDES)-BEYOND(0)))continue;          /* beside the screen */
            colour=colours[q->colour&((1<<PART_BITS)-1)];lift=q->colour&LIFTED?LIFT:0;
            if (!(any&BEYOND(FAR)))out=club_quad(out,colour,LIFTED_PLACE(a),LIFTED_PLACE(b),LIFTED_PLACE(d),LIFTED_PLACE(e));
            else {
                const float *m=v->turned+12*PART_OF(q);
                out=club_triangle(m,v->points,q->p,colour,any,c,out);
                if (d!=e)out=club_triangle(m,v->points,q->p+1,colour,any,c,out);
            }
            LOOP_PAD();
        }
        LOOP_PAD();
    }
    club_ended(list,club_closed(first,out));
}

static u32 club_tick;
/* on a layer of the game's: whether the club was drawn */
u32 club_shown(s32 layer)
{
    u8 *model=club_model();
    const club_t *c=(const club_t *)(model+CLUB_HEAD);
    u32 *order,*list,first;
    view_t view;
    if (!model || !club_unpacked() || c->magic<CLUB_MAGIC || c->magic>CLUB_TEXTURED || (c->magic&0xffffff)!=(CLUB_MAGIC&0xffffff))return 0;
    list=(u32 *)(model+c->at_list);
    first=!list[0];
    if (first)club_tick=0;                              /* just loaded */
    if (c->magic==CLUB_ROTATION && (first || club_tick&1)) {
        const gems_t *g=(const gems_t *)(model+c->at_faces);
        if (first) {rotation.spin=0;rotation.turn=rotation.up=0.f;}
        rotation_step(g);
        club_light(g,(u32 *)(model+c->at_colours));
    }
    club_view(model,c,(club_tick+1)/2%c->frames,&view);
    if (first || club_tick&1)club_points(c,&view);
    if (!(club_tick&1)) {
        if (c->magic==CLUB_TEXTURED)club_shade((const lit_t *)(model+c->at_faces),view.turned,(u32 *)(model+c->at_colours));
        club_build(model,c,&view);
    }
    if (c->magic==CLUB_TEXTURED)club_textures();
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
