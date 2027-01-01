/* the one-list folders of a chart, by its level and its save record (as 0x213550 sorts the game's songs) */
static s32 level_vf(s32 k, s32 d, s32 dp)
{
    s32 lv = slot_summary(k)[SUM_LEVELS + (dp ? 5 : 0) + d];
    return lv >= 1 && lv <= 12 ? VF_LEVEL + lv - 1 : -1;
}
static s32 grade_vf(const u8 *save)
{
    s32 g = save[0xb] >> 4;
    return g < 8 ? VF_GRADE + g : g == 9 ? VF_NOPLAY : -1;
}
static s32 lamp_vf(const u8 *save)
{
    s32 l = save[0xf] >> 5;
    if (l == 5 && RM_ACTIVE(RM_EXHARD) && save[0x1b] >> 7) return VF_EXHARD;
    return VF_LAMP + (l >= 6 ? 0 : l <= 1 ? 5 : 6 - l);
}
static int failed_save(const u8 *save) { return save[0xf] >> 5 == 1; }
