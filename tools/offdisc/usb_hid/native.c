/* This adapter is called only at the retail PADMAN setup/read call sites.
 * It doesn't change FUN_0013b710 history, detection, delay or judgement. */
#include "native.h"
#include "turntable.h"
mu_native_config usb_input_config = {MU_NATIVE_VERSION, {0, 0}, 0, 0};
mu_frame usb_input_frames[2] __attribute__((aligned(128)));
static mu_frame usb_input_snapshot;
static unsigned usb_input_seen, usb_input_stale, usb_input_armed;
static unsigned usb_input_type_seen[2];
static tt_state usb_input_turn[2];
static unsigned char usb_input_menu[2];      /* its directions are a menu's (usb_input_turning) */
static int usb_input_moved[2];               /* lines a port's turntable turned in this frame */
/* Dedicated cache lines: cached neighbour writes cannot overwrite uncached arm data. */
static unsigned usb_input_arm_words[32] __attribute__((aligned(128)));
typedef struct { void *source, *destination; unsigned bytes, attributes; } mu_arm_transfer;
#ifndef MU_NATIVE_TEST
#define MU_SETUP(p) ((void (*)(void *))0x13ba60)(p)
#define MU_ARM_WORDS ((volatile unsigned *)((unsigned)usb_input_arm_words | 0x20000000))
/* Exact retail sceSifSetDma syscall wrapper, confirmed at 0x10f020. */
#define MU_ARM_DMA(d) ((int (*)(mu_arm_transfer *, int))0x10f020)(d, 1)
#define MU_ARM_BARRIER() __asm__ volatile("sync" ::: "memory")
#define MU_READ(p, s, b) ((int (*)(int, int, void *))0x11b9d8)(p, s, b)
#define MU_TYPE(p) ((void (*)(void *))0x13b620)(p)
#define MU_PLAYING() (fs_word(0x2ad5e8) && fs_phase() >= 2 && fs_phase() < 8 && !play_preview_record)
#define MU_GAME() skin.home_game
#define MU_DMA_FRAMES                                                          \
  ((volatile mu_frame *)((unsigned)usb_input_frames | 0x20000000))
#endif
#ifdef MU_NATIVE_TEST
#ifndef MU_TYPE
#define MU_TYPE(p) ((void)(p))
#endif
#endif
/* One boot-time 16-byte EE->IOP arm, after native SIF/PAD initialization.
 * No RPC, waits or recurring transfers in the input path. Source is written
 * uncached and left immutable once queued; the native sampler stays unchanged. */
static void usb_input_arm(void) {
  if (usb_input_armed) return;
  unsigned address=usb_input_config.gate_address;
  if (!usb_input_config.gate_token || address<0x1000 || address>0x1ffff0 || (address&15)) return;
  volatile unsigned *words=MU_ARM_WORDS;
  words[0]=usb_input_config.gate_token;words[1]=1;words[2]=0;words[3]=0;
  MU_ARM_BARRIER();
  mu_arm_transfer transfer={usb_input_arm_words,(void *)(unsigned long)address,16,0};
  if (MU_ARM_DMA(&transfer)>0) usb_input_armed=1;
}
static int usb_input_get(void) {
  volatile mu_frame *frames = MU_DMA_FRAMES;
  mu_frame candidate;
  unsigned newest = 0;
  for (unsigned i = 0; i < 2; i++) {
    if (!mu_snapshot(&candidate, frames + i))
      continue;
    if (newest && (int)(candidate.head - newest) <= 0)
      continue;
    if (usb_input_seen && (int)(candidate.head - usb_input_seen) < 0)
      continue;
    usb_input_snapshot = candidate;
    newest = candidate.head;
  }
  if (newest && newest != usb_input_seen) {
    usb_input_seen = newest;
    usb_input_stale = 0;
  } else if (usb_input_stale < 120)
    usb_input_stale++;
  /* Fail neutral if the publisher dies. Unchanged HID reports don't time
   * out: the IOP heartbeat still advances without new USB transfers. */
  return usb_input_seen && usb_input_stale < 4;
}
void usb_input_setup(void *pad) {
  unsigned char *p = pad;
  unsigned port = *(unsigned *)(p + 0x100);
  if (port >= 2 || !usb_input_config.owned[port]) {
    MU_SETUP(pad);
    return;
  }
  usb_input_arm();
  if (!port || !usb_input_config.owned[0])
    usb_input_get(); /* one snapshot for both ports */
  unsigned connected = usb_input_seen && usb_input_stale < 4 &&
                       usb_input_snapshot.connected[port];
  if(!connected)usb_input_turn[port].ready=0,usb_input_moved[port]=0;     /* it is not read then */
  unsigned type=usb_input_snapshot.reserved[3+port];
  if(connected && type<=MK_5KEY && usb_input_type_seen[port]!=type){
    /* A controller-family change is a port setup transition. Only this port's
     * repeat/history/mapping state is reset; no new gameplay debounce. */
    for(unsigned i=0x10a;i<0x11c;i++){p[i]=0;
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
    for(unsigned i=0x120;i<0x178;i++){p[i]=0;
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
    *(unsigned *)(p+0x11c)=0;usb_input_type_seen[port]=type;
  }
  *(unsigned *)(p + 0x104) = connected ? 5 : 0;
  p[0x108] = 0;
}
void usb_input_type(void *pad){
  MU_TYPE(pad);unsigned char *p=pad;unsigned port=*(unsigned *)(p+0x100);
  if(port>=2||!usb_input_config.owned[port]||*(unsigned *)(p+0x104)!=5)return;
  unsigned type=usb_input_snapshot.reserved[3+port];
  *(unsigned *)(p+0x11c)=type==MK_DUALSHOCK?4:type==MK_5KEY?3:2;
  if(type==MK_7KEY)*(unsigned short *)(p+0x10a)&=0x1fff;
}
u32 usb_input_scene;                         /* the method table of the scene that runs: songdb.S scene_frame_hook */
/* How far a turntable turns for a row, and the frames until the next, as the arcades of SIRIUS (bm2dx.exe), Resort Anthem and Lincle
 * (bm2dx.dll: calls of 0x10011ac0 and of 0x1000fa30) have it in the same menu; a menu that they lack is as their mode select.
 * All others are lists of songs or courses: 8 lines, without a pause (0x45af55). */
static void usb_input_pace(unsigned *lines, unsigned *pause) {
  enum { MODE, CLASS, NAME };
  static const unsigned char pace[3][3][2] = {
      {{10, 15}, {6, 0}, {6, 0}},            /* 0x458c7e, and not before MODE_UP has run; 0x451b84; 0x44c387 */
      {{10, 0}, {8, 0}, {6, 0}},             /* 0x10046d59, 0x100442a0; 0x1003f876; 0x100674d5 */
      {{10, 19}, {8, 0}, {6, 0}},            /* 0x10048c91, 0x100482f0; 0x10043d05; 0x10054b55 */
  };
  static const struct { u32 scene, as; } menu[] = {
      {0x2aaae0, MODE}, {0x2ab140, CLASS}, {0x2aac90, NAME},
      {0x2ab0b0, MODE}, {0x2aab70, MODE}, {0x2ac280, MODE}, {0x2ac040, MODE}, {0x2ab620, MODE}, {0x2aae40, MODE}, {0x2aaa50, MODE},
      /* PLAY MODE, CUSTOMIZE, OPTIONS, SAVE & LOAD, GALLERY, STATISTICS, CONTROLLER SETUP */
  };
  unsigned arcade = MU_GAME() ? MU_GAME() - GAME_SIRIUS : 0;
  *lines = 8; *pause = 0;
  for (unsigned i = 0; i < sizeof menu / sizeof *menu; i++) {
    if (menu[i].scene == usb_input_scene) { *lines = pace[arcade][menu[i].as][0]; *pause = pace[arcade][menu[i].as][1]; }
#ifndef MU_NATIVE_TEST
    LOOP_PAD();
#endif
  }
}
/* The two directions of a turntable; clockwise is down in a menu, as in the arcade, and up in EMPRESS's own */
static unsigned usb_input_turning(unsigned port, unsigned logical) {
  tt_state *t = usb_input_turn + port;
  int place = (int)usb_input_snapshot.turn[port], playing = MU_PLAYING(), way;
  unsigned lines, pause;
  if (place < 0) {
    t->ready = 0;
    usb_input_moved[port] = 0;
    way = (int)(logical >> MK_CW & 1) - (int)(logical >> MK_CCW & 1);
  } else {
    usb_input_moved[port] = tt_step(t, (unsigned)place >> 8);
    usb_input_pace(&lines, &pause);
    int scratch = tt_scratch(t), row = tt_menu(t, lines, pause);
    way = playing ? scratch : row;
  }
  usb_input_menu[port] = !playing;
  if (!playing) way = -way;
  return (logical & ~(1u << MK_CCW | 1u << MK_CW)) | (way > 0 ? 1u << MK_CW : way < 0 ? 1u << MK_CCW : 0);
}
int usb_input_turned(unsigned port, int *lines) {
  *lines = usb_input_moved[port];
  return usb_input_config.owned[port] && usb_input_turn[port].ready;
}
int usb_input_read(int port, int slot, void *packet) {
  if ((unsigned)port >= 2 || !usb_input_config.owned[port])
    return MU_READ(port, slot, packet);
  if (slot || usb_input_stale >= 4 || !usb_input_seen ||
      !usb_input_snapshot.connected[port])
    return usb_input_turn[port].ready = 0;
  unsigned type=usb_input_snapshot.reserved[3+port];
  unsigned logical = usb_input_snapshot.logical[port] & mk_control_mask(type);
  if (type == MK_DUALSHOCK) usb_input_turn[port].ready = usb_input_menu[port] = 0;
  else logical = usb_input_turning(port, logical);
  /* Inverse native KOC tables; kept here allocation/libc free. */
  static const unsigned short map[2][11] = {
      {8, 0x40, 4, 0x80, 2, 0x1000, 1, 0x800, 0x100, 0x10, 0x20},
      {0x10, 0x20, 8, 0x40, 4, 0x80, 2, 0x800, 0x100, 0x1000, 1}};
  unsigned buttons = 0xe000;
  for (unsigned i = 0; i < 11; i++)
    if (logical >> i & 1)
      buttons |= map[port][i];
  if(type==MK_DUALSHOCK){
    static const unsigned short ds[14]={0x1000,0x4000,0x8000,0x2000,0x10,0x40,0x80,0x20,4,1,8,2,0x800,0x100};
    buttons=0;for(unsigned i=0;i<14;i++){if(logical>>i&1)buttons|=ds[i];
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
  }else if(type==MK_5KEY){
    static const unsigned short five[11]={0x80,4,0x40,8,0x20,0,0,0x800,0x100,0x4000,0x1000};
    buttons=0;for(unsigned i=0;i<11;i++){if(logical>>i&1)buttons|=five[i];
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
  }
  unsigned char *b = packet;
  for (unsigned i = 0; i < 32; i++) {
    b[i] = 0;
#ifndef MU_NATIVE_TEST
    LOOP_PAD();
#endif
  }
  b[1] = 0x41;
  b[2] = ~buttons >> 8;
  b[3] = ~buttons;
  return 4;
}
#ifndef MU_NATIVE_TEST
/* 0x1e8d50, a frame's scratches: SIRIUS takes a frame off how late one is (0x42a9e5), as it takes that long to see that the turntable
 * moves. Not of AUTO PLAY's and A-SCR's. */
#define MU_LATE(port) (*(volatile s32 *)(unsigned long)(0x79db1c + (port) * 0x40))
void usb_input_scratch(void) {
  int lines;
  scratch_early = 0;
  for (unsigned port = 0; port < 2; port++) {
    LOOP_PAD();
    if (usb_input_turned(port, &lines) && !(fs_auto() >> port & 1)) scratch_early |= 1u << port;
  }
  for (unsigned port = 0; port < 2; port++) { LOOP_PAD(); if (scratch_early >> port & 1) MU_LATE(port)--; }
  ((void (*)(void))0x1e8d50)();
  for (unsigned port = 0; port < 2; port++) { LOOP_PAD(); if (scratch_early >> port & 1) MU_LATE(port)++; }
  scratch_early = 0;
}
#endif
