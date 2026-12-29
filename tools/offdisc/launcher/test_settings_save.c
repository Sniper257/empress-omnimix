/* Host test: saving the settings twice leaves each one there once (tools/release/test_launcher_c.py builds it 32-bit). */
#define main launcher_main
#include "main.c"
#undef main
#include <assert.h>
static int times(const char *text, const char *key)
{
    int n = 0;
    for (const char *p = text; (p = strstr(p, key)); p++) n += (p == text || p[-1] == '\n') && p[strlen(key)] == ' ';
    return n;
}
int main(void)
{
    cfg_load();
    assert(!save_config_error);
    for (unsigned k = 0; k < 4; k++) shared_options.hid_height[k] = shared_options.lift_span[k] = 10 + k;
    for (int turn = 0; turn < 3; turn++) assert(!cfg_save());
    char *text = cfg_read_text();
    assert(text);
    for (unsigned k = 0; k < MM_KEY_COUNT; k++) assert(times(text, mm_keys[k]) <= 1);
    assert(times(text, "hidh4") == 1 && strstr(text, "hidh4 13"));
    free(text);
    cfg_load();
    assert(!save_config_error && shared_options.hid_height[3] == 13);
    return 0;
}
