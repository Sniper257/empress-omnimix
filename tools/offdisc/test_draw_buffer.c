/* Host test of draw_buffer.c: a heap of one gap, which graphics fill before the buffer is made. */
#include <assert.h>
#include <stdio.h>
typedef unsigned u32;typedef int s32;
#define LOOP_PAD()
#define DRAW_BUFFER_TEST
static u32 gap,held,made,asked,tries;
static char block;
static void *asset_frame_back_alloc(u32 n){if(n>gap)return 0;gap-=n;held=n;return &block;}
static void asset_frame_back_free(void *p){assert(p==&block&&held);gap+=held;held=0;}
#define draw_buffer_made() made
static void draw_buffer_make(s32 packets){
 u32 n=(packets?packets*32+2000:194000)*8;tries++;if(n<=gap){made=1;asked=n;gap-=n;}
}
#include "draw_buffer.c"
static void start(u32 bytes){gap=bytes;held=made=asked=tries=0;draw_buffer_space=0;heap_grown=0;}
static void graphics(u32 bytes){gap=gap>bytes?gap-bytes:0;}
int main(void){
 start(4000000);graphics(1000000);draw_buffer_alloc(0);assert(made&&asked==1552000&&tries==1);
 /* the game asks with 0: no room must still end with a buffer */
 start(1165440);draw_buffer_alloc(0);assert(made&&asked<=1165440&&asked>900000);
 /* held before the graphics, the buffer has its full size */
 start(2000000);draw_buffer_reserve();draw_buffer_reserve();assert(held==DRAW_BUFFER_BYTES);
 graphics(400000);draw_buffer_alloc(0);assert(made&&asked==1552000&&!held);
 /* an ordinary list build holds nothing; after a growth it does; never beside a buffer */
 start(4000000);draw_buffer_hold();assert(!held);heap_grown=1;draw_buffer_hold();assert(held);
 draw_buffer_release();assert(!held&&gap==4000000);made=1;draw_buffer_hold();assert(!held);
 puts("draw buffer: ok");return 0;
}
