#ifndef MEGAMIX_TURNTABLE_H
#define MEGAMIX_TURNTABLE_H
/* A turntable by its place, 0 to 255 and round again, once a frame, by SIRIUS's own rules (bm2dx.exe 2009122100). */
typedef struct {
  unsigned char place[8], still[8], at, ready, row_at;
  signed char way, row;             /* 1 clockwise, -1 the other way */
  unsigned char wait;               /* frames until the next row counts */
  unsigned age;
} tt_state;

static int tt_between(unsigned to, unsigned from) { return (signed char)(to - from); }

/* Lines the place moved since the last frame */
static int tt_step(tt_state *t, unsigned place) {
  if (!t->ready) {
    for (unsigned i = 0; i < 8; i++) {
      t->place[i] = place;
      t->still[i] = 1;
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
    t->ready = 1; t->at = t->way = t->row = t->wait = 0; t->row_at = place;
  }
  int moved = tt_between(place, t->place[t->at]);
  t->at = (t->at + 1) & 7;
  t->place[t->at] = place;
  t->still[t->at] = !moved;
  return moved;
}

/* While playing (0x42a710): two within two frames begin a scratch, eight frames without any end it. Turned round, it is another one, but
 * for its first four frames, when it only changes its way. */
static int tt_scratch(tt_state *t) {
  int two = tt_between(t->place[t->at], t->place[(t->at + 6) & 7]);
  t->age++;
  if (two > 1 || two < -1) {
    int way = two > 0 ? 1 : -1;
    if (!t->way) t->age = 0, t->way = way;
    else if (t->way != way) t->way = t->age < 4 ? way : 0;
  } else if (t->way) {
    unsigned still = 0;
    for (unsigned i = 0; i < 8; i++) {
      still += t->still[i];
#ifndef MU_NATIVE_TEST
      LOOP_PAD();
#endif
    }
    if (still == 8) t->way = 0;
  }
  return t->way;
}

/* Everywhere else (0x4044d0): a row for each `lines`, one frame long; after one, `pause` frames without, while the menu still moves */
static int tt_menu(tt_state *t, unsigned lines, unsigned pause) {
  unsigned place = t->place[t->at];
  int far = tt_between(place, t->row_at), before = t->row;
  t->row = far >= (int)lines ? 1 : far <= -(int)lines ? -1 : 0;
  if (t->row) t->row_at = place;
  if (t->wait) return t->wait--, 0;
  if (!t->row || t->row == before) return 0;
  t->wait = pause;
  return t->row;
}
#endif
