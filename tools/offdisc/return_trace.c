/* Debug builds only: from each RESULT exit until the song list has run 3600 frames, a 128-byte record
 * (logs/return-NNNN.bin), appended and closed as it goes so the file survives a crash. The heap's two allocate
 * entries are lent for that time: every failed allocation and every one of 128 KiB or more writes a record.
 * Records also come when the scene or step changes, when a 16 KiB chunk of the runtime's code or of the
 * launcher's tables changes, and every 30 frames that the pad hook or the song list runs.
 * Record ('RTN2'): serial, frame, scene, step, walk status << 16 | free blocks, free bytes, largest, kind
 * (0 tick, 1 large, 2 failed), size, caller, result, changed chunks, 3 of their addresses, then the last 8
 * allocations (size, caller) before this one, oldest first. */
#define RT_CHUNK 0x4000u
#define RT_MAX 192u
#define RT_SELECT_FRAMES 3600u
#define RT_SWEEP 8u
#define RT_LARGE 0x20000u
#define rt_scene() (*(volatile u32 *)0x2ad534)
#define rt_heap() (*(volatile u32 *)0x2ad000)
extern s32 vd_exit_append(const char *,u32 *,const void *,u32);
extern char __text_end[],__blob_end[];
extern void rt_front_hook(void),rt_back_hook(void);
volatile u32 rt_step,rt_sp,rt_ra;
static u32 rt_armed,rt_frame_n,rt_select_n,rt_serial,rt_chunks,rt_cursor,rt_last[3],rt_records,rt_changes,rt_busy;
static u32 rt_lo[RT_MAX],rt_hi[RT_MAX],rt_sum[RT_MAX],rt_changed[3],rt_recent[8][2],rt_recent_at;
static u32 *rt_vtable,rt_orig[2];
static char rt_path[160];
static u32 rt_hash(u32 i)
{
    const volatile u32 *p=(const volatile u32 *)(unsigned long)rt_lo[i];
    u32 h=2166136261u;
    for(u32 k=0,n=(rt_hi[i]-rt_lo[i])/4;k<n;k++){h=(h^p[k])*16777619u;LOOP_PAD();}
    return h;
}
static void rt_region(u32 lo,u32 hi)
{
    lo&=~3u;hi&=~3u;
    for(;lo<hi && rt_chunks<RT_MAX;lo+=RT_CHUNK){rt_lo[rt_chunks]=lo;rt_hi[rt_chunks++]=hi-lo<RT_CHUNK?hi:lo+RT_CHUNK;LOOP_PAD();}
}
static void rt_write(u32 kind,u32 size,u32 caller,u32 result)
{
    u32 r[32],total=0,largest=0,count=0,status;
    if(rt_busy || rt_records>=255)return;
    rt_busy=1;
    status=asset_heap_walk(&total,&largest,0,0,&count);
    r[0]=0x324e5452u;r[1]=rt_records;r[2]=rt_frame_n;r[3]=rt_scene();r[4]=rt_step;
    r[5]=status<<16|(count>0xffffu?0xffffu:count);r[6]=total;r[7]=largest;
    r[8]=kind;r[9]=size;r[10]=caller;r[11]=result;r[12]=rt_changes;
    for(u32 i=0;i<3;i++){r[13+i]=i<rt_changes?rt_changed[i]:0;LOOP_PAD();}
    for(u32 i=0;i<8;i++){u32 *a=rt_recent[(rt_recent_at+i)&7];r[16+i*2]=a[0];r[17+i*2]=a[1];LOOP_PAD();}
    if(vd_exit_append(rt_path,&rt_serial,r,sizeof r)>=0){rt_records++;rt_changes=0;}
    rt_last[0]=rt_scene();rt_last[1]=rt_step;rt_last[2]=status;
    rt_busy=0;
}
/* the real caller: through the 1003b0 / 100320 wrappers it is the ra they saved at 0(sp) */
static u32 rt_caller(u32 sp,u32 ra){return (ra==0x1003dcu || ra==0x10034cu) && sp>=0x100000u && sp<0x2000000u && !(sp&3)?*(volatile u32 *)(unsigned long)sp:ra;}
static void *rt_note(void *p,u32 size,u32 caller)
{
    u32 *a=rt_recent[rt_recent_at++&7];
    if(!p)rt_write(2,size,caller,0);
    else if(size>=RT_LARGE)rt_write(1,size,caller,(u32)(unsigned long)p);
    a[0]=size;a[1]=caller;
    return p;
}
void *rt_front(void *heap,u32 size)
{
    u32 caller=rt_caller(rt_sp,rt_ra);
    return rt_note(((void *(*)(void *,u32))(unsigned long)rt_orig[0])(heap,size),size,caller);
}
void *rt_back(void *heap,u32 size,u32 flags)
{
    u32 caller=rt_caller(rt_sp,rt_ra);
    return rt_note(((void *(*)(void *,u32,u32))(unsigned long)rt_orig[1])(heap,size,flags),size,caller);
}
static void rt_disarm(void)
{
    if(rt_vtable){rt_vtable[3]=rt_orig[0];rt_vtable[5]=rt_orig[1];rt_vtable=0;}
    rt_armed=0;
}
void rt_arm(void)
{
    const char *prefix=(const char *)(unsigned long)input_probe.path,*name="return-";
    u32 len=0,tables=((u32)(unsigned long)__blob_end+127u)&~127u,end=(u32)(unsigned long)asset_memory.texture_work,heap=rt_heap();
    if(rt_armed || !prefix)return;
    while(len<140 && prefix[len]){rt_path[len]=prefix[len];len++;LOOP_PAD();}
    if(len<6 || len>=140)return;
    for(len-=6;*name;name++){rt_path[len++]=*name;LOOP_PAD();}   /* "input-" */
    rt_path[len]=0;
    rt_chunks=0;
    rt_region(0x7c4700u,(u32)(unsigned long)__text_end);
    rt_region(tables,end>tables && end<0x994700u?end:0x952a80u);
    for(u32 i=0;i<rt_chunks;i++){rt_sum[i]=rt_hash(i);LOOP_PAD();}
    for(u32 i=0;i<8;i++){rt_recent[i][0]=rt_recent[i][1]=0;LOOP_PAD();}
    rt_serial=rt_frame_n=rt_select_n=rt_cursor=rt_changes=rt_records=rt_recent_at=rt_busy=0;
    rt_last[0]=rt_last[1]=rt_last[2]=~0u;
    if(heap>=0x100000u && heap<0x2000000u && !(heap&3)){
        u32 *v=(u32 *)(unsigned long)*(volatile u32 *)(unsigned long)heap;
        if((u32)(unsigned long)v>=0x100000u && (u32)(unsigned long)v<0x2000000u){
            rt_orig[0]=v[3];rt_orig[1]=v[5];rt_vtable=v;
            v[3]=(u32)(unsigned long)rt_front_hook;v[5]=(u32)(unsigned long)rt_back_hook;
        }
    }
    rt_armed=1;rt_write(0,0,0,0);
}
static void rt_tick(void)
{
    u32 total=0,largest=0,count=0,status;
    if(!rt_armed)return;
    for(u32 k=0;k<RT_SWEEP;k++){
        u32 h=rt_hash(rt_cursor);
        if(h!=rt_sum[rt_cursor]){
            rt_sum[rt_cursor]=h;
            if(rt_changes<3)rt_changed[rt_changes]=rt_lo[rt_cursor];
            rt_changes++;
        }
        if(++rt_cursor>=rt_chunks)rt_cursor=0;
        LOOP_PAD();
    }
    status=asset_heap_walk(&total,&largest,0,0,&count);
    if(rt_changes || rt_scene()!=rt_last[0] || rt_step!=rt_last[1] || status!=rt_last[2] || !(rt_frame_n%30))rt_write(0,0,0,0);
    rt_frame_n++;
}
static void rt_frame(void){rt_tick();}
void rt_select(void){if(rt_armed){rt_tick();if(++rt_select_n>=RT_SELECT_FRAMES)rt_disarm();}}
