/* Open PS2 Loader, its forks and Neutrino bring a USB host of their own into a game (from a USB drive, and for PADEMU) at every restart of the
 * IOP, from an image below 0x100000 that a table names: {address, size, and in the top byte its number}. It asks 4 bytes of a device and resets
 * one that answers with a whole packet (Yuancon's controllers) for ever. Here the table names ours, for the restarts that this program makes. */
#ifndef MEGAMIX_LOADER_USB_H
#define MEGAMIX_LOADER_USB_H
#include <string.h>
#ifndef LU_AT
#define LU_AT(address) ((void *)(address))
#endif
#define LU_FROM 0x80000u
#define LU_END 0x100000u
#define LU_NAME "USB_driver"                            /* of the SDK's usbd.irx, and of Sony's */
static struct { unsigned at, was[2]; } lu_theirs;

static int lu_is_host(unsigned image, unsigned bytes)
{
    const unsigned *elf = LU_AT(image);
    const char *p = LU_AT(image);
    if (image & 15 || image < LU_FROM || bytes < 0x1000 || bytes > 0x20000 || image + bytes > LU_END || *elf != 0x464c457f) return 0;
    for (unsigned i = 0; i + sizeof LU_NAME <= bytes; i++) if (p[i] == LU_NAME[0] && !memcmp(p + i, LU_NAME, sizeof LU_NAME)) return 1;
    return 0;
}
/* Whether there is one; then the next restart of the IOP starts ours, which has to stay where it is until loader_usb_back() */
static int loader_usb_ours(const void *image, unsigned bytes)
{
    for (unsigned at = LU_FROM; at < LU_END - 4; at += 4) {
        unsigned *entry = LU_AT(at);
        if (!lu_is_host(entry[0], entry[1] & 0xffffff)) continue;
        lu_theirs.at = at; lu_theirs.was[0] = entry[0]; lu_theirs.was[1] = entry[1];
        entry[0] = (unsigned)(unsigned long)image;
        entry[1] = (entry[1] & 0xff000000) | bytes;
        return 1;
    }
    return 0;
}
static void loader_usb_back(void)
{
    if (lu_theirs.at) memcpy(LU_AT(lu_theirs.at), lu_theirs.was, sizeof lu_theirs.was);
    lu_theirs.at = 0;
}
#endif
