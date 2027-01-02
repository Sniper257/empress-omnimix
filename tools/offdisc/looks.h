/* The older arcades whose look or whose PS2 game there is: songdb.h, and the tests of what asks for them */
#ifndef LOOKS_H
#define LOOKS_H
enum { GAME_SIRIUS = 1, GAME_RESORT, GAME_LINCLE };   /* launcher/home.h HOMES */
/* Two questions that are never mixed. Whose LOOK the screens have, in OMNIMIX too: look_is, look_later (Resort Anthem's and Lincle's), look_any.
 * And which arcade's PS2 GAME it is, with its modes, events and saves: home_game, 0 in OMNIMIX */
#ifndef LOOK_NOW
#define LOOK_NOW skin.menu_look
#endif
#define look_is(game) (LOOK_NOW == (game))
#define look_later() (LOOK_NOW >= GAME_RESORT)
#define look_any() (LOOK_NOW != 0)
#endif
