import numpy as np
import pytest

F = pytest.importorskip('afp_blend')

IDENTITY = np.array([1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0, 0, 0, 0])
NO_MASK = np.zeros((0, 0), np.uint8)


def draw(img, tex, func=0, aa=F.AA_NONE, add=(0, 0, 0, 0), mult=(1, 1, 1, 1)):
    F._composite(img, tex, NO_MASK, IDENTITY, False, 0, img.shape[1], 0, img.shape[0], 1.0, 1.0,
                 np.array(add, float), np.array(mult, float), func, aa)
    return img


def test_opaque_texture_is_copied_and_the_rest_kept():
    tex = np.random.default_rng(1).integers(0, 256, (8, 8, 4), dtype=np.uint8)
    tex[..., 3] = 255
    img = draw(np.zeros((12, 12, 4), np.uint8), tex)
    assert (img[:8, :8] == tex).all() and not img[8:].any() and not img[:, 8:].any()


def test_blends():
    dst = np.full((1, 1, 4), 100, np.uint8)
    half = np.array([[[200, 200, 200, 128]]], np.uint8)
    assert draw(dst.copy(), half)[0, 0].tolist() == [120, 120, 120, 255]     # values from bemaniutils' blend.py
    assert draw(dst.copy(), half, func=8)[0, 0].tolist() == [200, 200, 200, 228]
    assert draw(dst.copy(), half, func=9)[0, 0].tolist() == [0, 0, 0, 100]
    assert draw(dst.copy(), half, func=13)[0, 0].tolist() == [157, 157, 157, 100]


def test_antialiasing_matches_blend_py():
    tex = np.full((8, 8, 4), 200, np.uint8)
    for aa, centre in ((F.AA_UNSCALED_SSAA, 155), (F.AA_SSAA, 155), (F.AA_SSAA_OR_BILINEAR, 157)):
        img = draw(np.zeros((8, 8, 4), np.uint8), tex, aa=aa)
        assert img[4, 4].tolist() == [centre] * 3 + [255] and img[0, 0].tolist() == [155, 155, 155, 255]
