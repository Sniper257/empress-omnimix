/* Debug builds only: from each RESULT exit until the song list is back, a 128-byte record (logs/return-NNNN.bin)
 * whenever the scene or step changes, the native free list stops walking, or a 16 KiB chunk changes in the game's
 * code, the runtime's code or the launcher's tables; a heartbeat every 30 frames. Records are appended and closed
 * as they go, so the file survives a crash. Record: 'RTN1', serial, frame, scene, step, walk status << 16 | free
 * blocks, free bytes, largest, changed chunk count, then up to 23 changed chunk addresses. */
#define RT_CHUNK 0x4000u
#define RT_MAX 256u
#define RT_FRAMES 2400u
#define RT_SWEEP 8u
#define rt_scene() (*(volatile u32 *)0x2ad534)
extern s32 vd_exit_append(const char *,u32 *,const void *,u32);
extern char __text_end[],__blob_end[];
volatile u32 rt_step;
static u32 rt_armed,rt_frame_n,rt_serial,rt_chunks,rt_cursor,rt_last[3],rt_pending,rt_records,rt_changes;
static u32 rt_lo[RT_MAX],rt_hi[RT_MAX],rt_sum[RT_MAX],rt_changed[23];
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
void rt_arm(void)
{
    const char *prefix=(const char *)(unsigned long)input_probe.path,*name="return-";
    u32 len=0,tables=((u32)(unsigned long)__blob_end+127u)&~127u,end=(u32)(unsigned long)asset_memory.texture_work;
    if(rt_armed || !prefix)return;
    while(len<140 && prefix[len]){rt_path[len]=prefix[len];len++;LOOP_PAD();}
    if(len<6 || len>=140)return;
    for(len-=6;*name;name++){rt_path[len++]=*name;LOOP_PAD();}   /* "input-" */
    rt_path[len]=0;
    rt_chunks=0;
    rt_region(0x100000u,0x2a8000u);
    rt_region(0x7c4700u,(u32)(unsigned long)__text_end);
    rt_region(tables,end>tables && end<0x994700u?end:0x952a80u);
    for(u32 i=0;i<rt_chunks;i++){rt_sum[i]=rt_hash(i);LOOP_PAD();}
    rt_serial=rt_frame_n=rt_cursor=rt_changes=rt_records=0;rt_last[0]=rt_last[1]=rt_last[2]=~0u;
    rt_pending=1;rt_armed=1;
}
static void rt_write(u32 status,u32 count,u32 total,u32 largest)
{
    u32 r[32];
    for(u32 i=0;i<32;i++){r[i]=0;LOOP_PAD();}
    r[0]=0x314e5452u;r[1]=rt_records;r[2]=rt_frame_n;r[3]=rt_scene();r[4]=rt_step;
    r[5]=status<<16|(count>0xffffu?0xffffu:count);r[6]=total;r[7]=largest;r[8]=rt_changes;
    for(u32 i=0;i<23 && i<rt_changes;i++){r[9+i]=rt_changed[i];LOOP_PAD();}
    if(vd_exit_append(rt_path,&rt_serial,r,sizeof r)<0)return;   /* busy: again next frame */
    rt_records++;rt_changes=0;rt_pending=0;
}
static void rt_frame(void)
{
    u32 total=0,largest=0,count=0,status;
    if(!rt_armed)return;
    for(u32 k=0;k<RT_SWEEP;k++){
        u32 h=rt_hash(rt_cursor);
        if(h!=rt_sum[rt_cursor]){
            rt_sum[rt_cursor]=h;
            if(rt_changes<23)rt_changed[rt_changes]=rt_lo[rt_cursor];
            rt_changes++;rt_pending=1;
        }
        if(++rt_cursor>=rt_chunks)rt_cursor=0;
        LOOP_PAD();
    }
    status=asset_heap_walk(&total,&largest,0,0,&count);
    if(rt_scene()!=rt_last[0] || rt_step!=rt_last[1] || status!=rt_last[2] || !(rt_frame_n%30))rt_pending=1;
    rt_last[0]=rt_scene();rt_last[1]=rt_step;rt_last[2]=status;
    if(rt_pending && rt_records<255)rt_write(status,count,total,largest);
    if(++rt_frame_n>=RT_FRAMES)rt_armed=0;
}
