/* The song list's draw buffer (0x14b840: 1,552,000 bytes). The game takes it last, after the graphics, checks neither
 * that it got it nor where it ends, and draws over address 0 without it. Every screen frees the buffer and makes its
 * own. Where the heap is no longer as the game leaves it, the space is held at the top of the heap from before the
 * graphics load until the buffer is made; graphics that no longer fit whole load in sheets. */
#ifndef DRAW_BUFFER_TEST
#define draw_buffer_made() (*(volatile u32 *)(unsigned long)(*(volatile u32 *)0x2acc68+4))
#define draw_buffer_make(packets) (((void (*)(s32))0x14b840)(packets))
#define draw_buffer_free() (((void (*)(void))0x14b7e0)())
#ifdef SPR_ASYNC
#define draw_buffer_art_free() sa_retire()
#else
#define draw_buffer_art_free() ((void)0)
#endif
#endif
#define DRAW_BUFFER_BYTES 1552128u
#define DRAW_BUFFER_PACKETS 6000        /* the game's size, which its callers ask for as 0 */
static void *draw_buffer_space;
static u32 heap_grown;                  /* a large song bank has moved the workspace */
static void draw_buffer_release(void)
{
    if(draw_buffer_space)asset_frame_back_free(draw_buffer_space);
    draw_buffer_space=0;
}
static void draw_buffer_reserve(void)
{
    if(!draw_buffer_space && !draw_buffer_made())draw_buffer_space=asset_frame_back_alloc(DRAW_BUFFER_BYTES);
}
/* the song list's first folder is being built (song_window.c) */
void draw_buffer_hold(void)
{
    if(heap_grown)draw_buffer_reserve();
}
/* A buffer that still does not fit is made smaller, never left at address 0. */
void draw_buffer_alloc(s32 packets)
{
    draw_buffer_release();
    if(packets<=0)packets=DRAW_BUFFER_PACKETS;
    for(;;){
        draw_buffer_make(packets);
        if(draw_buffer_made() || packets<1000)return;
        packets-=packets/8;LOOP_PAD();
    }
}
/* A screen closes. The song list's title cache goes with it: left behind, it splits the space the next list needs. */
void draw_buffer_close(void)
{
    draw_buffer_art_free();
    draw_buffer_free();
}
/* The background's 3D model. The game does not check that it got the space and writes the model to address 0, so the
 * held space gives way first. */
void *model_alloc(u32 bytes)
{
    void *p=asset_alloc(bytes);
    if(!p && draw_buffer_space){draw_buffer_release();p=asset_alloc(bytes);}
    return p;
}
