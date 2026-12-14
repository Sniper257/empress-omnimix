"""Fix 05 of saboten731's EMPRESS MEGAMIX Fix Patcher v1.1-rc ("fix a freeze during gameplay"), MIT licence.

In 34 converted 9th/10th style keysound banks, a sample that a 0x40-flagged slot plays comes after an ordinary one;
the game needs those first. fixed() moves them to the front (keeping their order), with their data, and renumbers
the slot table. The pinned sizes and SHA256s, before and after, are the patcher's: identities stay the original's,
and every check accepts the fixed file too (accepted)."""
import hashlib
import struct

FIXED = {   # name: (bytes, original SHA256, fixed SHA256)
    'a/11/1c': (4339712, '20a6ab70584468d123c1d30a68cce9b7e7a976e43d9fa7a1462833f373407a66',
               '28760fc2c0fe2636806bd53c52b5cb32b881c6fff94c07a55db236b8f7f6436a'),
    'a/11/35': (5791744, '21035b48ae4797c7be7bf54716042a68b38162ecbb11cf4eb9a46c0a68c0ca92',
               '1616d8fc9df2499782f6e042a2e97ebd5495799e997a1020ab3b23a829ff525f'),
    'a/12/44': (3106816, '23349c456f167ed0783198ee22607767a821602637230320188272d08e1cb40d',
               '79a27fca6134e845aca51a76d75dade305405086067a51f6adb95afd6c84db7f'),
    'a/15/44': (5857280, '28f991d811fc6d11ef720d31bcc8a362bc601cb41315921e133d65b7e1c37d5d',
               '7107b68b936cfc23d9074d28e4d30d34c6e4897724d8221914d281b421e44ad0'),
    'a/17/39': (5402624, '2c9f82c3117572025daa6821d30373275640c7ff17d97415ee8bd546f189bb61',
               '8c36a8fd870418f1a57f58c440dc1af3349126e2248215529e4fa02d9b3a0925'),
    'a/19/0b': (5244928, '2f727154b50979925a94bc20bb3e02a401489c4ce0145956975649da651383a3',
               'e1c6dc7b52dffe1c061821db84841c2f3599b84c5072053ae7239f35d1893edf'),
    'a/1a/43': (3846144, '32895315ff998d12c7cff6983158e71a70b27f053ed21fcd9cfa35092fb8fae2',
               '28d22e1ab2e947e4bdf1fd5a237fb03976a80362bb764f08782e491e1295630c'),
    'a/1d/56': (6352896, '388528e7c814ab51ca22cf0d0513a5127a2385fec37184b5827a6c214833da94',
               '4cf8008bdd2941ca0af4ee1b5a5f0a2f7f6776551686df85f88ee709d960904a'),
    'a/20/12': (4263936, '3d225be9e3cbef3690100c130caa75ecfab438f3000c9f5e4e0be50907a6ac34',
               '1f8f7b0ddcee634c033cedc907896abd39b10bc5290401ef2b927e6c7daea5c2'),
    'a/26/35': (4147200, '4934401e66364cfb85fde4377af4e0de63b5a134687f805447074e3f97e6bf29',
               '6fd60709d2a0524d19e9f0a9d2abaaee3cbb611c9dc18a0c6c6d902ce04a28c4'),
    'a/2d/42': (5615616, '5721d54057e1f6aa38a1c70245a4a465a3b7d9693814b3d509c3f2af7d7ec304',
               'edb3f97d005aa563a39f00374cb6b3d6411c415f23baf68d9257724f5ad9df67'),
    'a/32/2c': (3276800, '5ff66442f840f990cf515ba884a0fa97378111a329cb8580e03ed621dcabc129',
               'a019abf2b8797d3bd7075c21b25882bf14fdd8d81e3296e60c915a2ab2448160'),
    'a/33/37': (6115328, '62507520743d5f26a2bbd3fb5fd1e45c61d490f3c07c9423e57d5e8f5c7cc5be',
               'bf7d8620ba0659a788e44298a285401ac0ebe6ff0915b74d5c4adab0aaa6957c'),
    'a/35/25': (6803456, '659f55ec8e606e70c0c5c650b4a0333cba46aee9d37151d04110979dc378f0ae',
               '52f494181721cafe21d7de5a81a00fc317d158239b9079b5e3e3b8ed5b488b84'),
    'a/36/2e': (6289408, '679a181ed8db041a8da5127d1b5e8935700deca2661dd5bbe7fb5c1ed0e48d5b',
               'f97d5c06e849965d41ee2549ad0fd0bdfcd5ba04119ee562291cc66667ae2fed'),
    'a/37/3f': (3928064, '69bcc1517f3eb61e1d2df10533d3f64d5d0aba35d1fc4aa60f1a76d86ac72cca',
               '1205ad51c1fdfe0e78f98929604215561e2a6a2020610cccb27fed53de8703eb'),
    'a/38/21': (4456448, '6ade384d0a8448f405a9168547e1605eda27a2b89fbcb9c7d829ff35c438651c',
               '0f7c4b16e5654c94dee11b27f60f1a1dde0d364f28202a0aacf956ee3f9ae7e5'),
    'a/38/26': (4339712, '6af146725d7cb4e70c197e2cec46827c798b7c23bde7c1509568742fb7bde777',
               '2ee4b10d0378a507cbafd8befdbfb0b041998162d6b464804c1f7f0c8253ca9b'),
    'a/38/4d': (2887680, '6bb032500c3a8fe84f367e09129b22b74c4553d667d175d7628cc7edfe137fd7',
               '603de12943f593b09834390b31ff13a3ca9692f648fa102c5c9149bf1408d89c'),
    'a/42/52': (3225600, '7e0763436364bca22cea19e98966150af462089eb238d867472b3ed55b52cf80',
               'ee68d4715f4b607a701c786957e1b23c3455aac2f26062ec1411a047e7856607'),
    'a/46/4f': (4329472, '85b993c471fe0ef5b5530648bb90f26d8dfa78af13620c8215c13b13507cc170',
               'fecf9fbf64d060d293884cfbe9c2565e7b967597d2fcbb42d1221f45c20a4076'),
    'a/47/01': (3254272, '86488a26b9f440e54e6ca6dab72861d42f03e95c1929a07c6a461f69b1684740',
               '0719d73cea9a0618dfec589cea03f895c910915e0723a92faa905ed414b32481'),
    'a/48/04': (4489216, '88661d056f11d84c73a6a0bc96ac0a4ab3f024d33cee8c1801c341b4f822a5c1',
               'cf6bd1c3bfefb011b78a2b4f4695341bcbff1017c3b890fe10afdbc3e2f6c372'),
    'a/50/05': (5208064, '981431bd7da0ab0d0aa35ecdd239b3563df2b284677d8bbe4ede7972431cdccb',
               'fc3a4f5b40ffbd37fee5b23306607f8058ca28b29300e52d06b0b9ed8a1dc3ee'),
    'a/50/38': (5568512, '9903814481c0b9db1fe78f1d1a94fe17cfa9648235a940f512d207ac9575f92d',
               '69e5383fa2f4b4511e961ad838a285c61180fb5c9b747145897de0a22ef9ac82'),
    'a/52/5e': (4456448, '9d993645b4dea1444c72b3c3e71cee67e2aff9bcc0692536d14444cacf8059ce',
               '9a5f6cf6870d02bad1f5b72f9c1c677e27e9cc6e8ed0bec078f106ec1c6ccab6'),
    'a/57/29': (3917824, 'a616b2bf4bd44b30095cd3dec9f555bdd48d394e9e84f688ced1666533a16a34',
               'bbc4742a5357e99393418399fccac102ea1b27523926ab61ee8d4e25f4cab420'),
    'a/5b/52': (5177344, 'ae428c14bf9f5b0a1e7e5c4f254e22d36059e1fc2bdc7c42f2775c5bea95be3e',
               'd561668760e9e41ae97ddd022eb23f2531f046a18dec7262d009106202d1ddac'),
    'a/5c/1b': (4102144, 'af0e90284bffe5dcdefbd04196fd784eafd7aa9131551da86d7b34227e437223',
               '53d4bd006d110a2444e2adeb805bdef3c31c8ae21708457794b0a732c9bacb5b'),
    'a/77/03': (4147200, 'e00ece0f6791750007ba06ca3b573bee2921a7b9b7b1b3ec0e2e138d599dd985',
               '0b7150bc331c7eb33efd0fe703af4120dbb1740935649b9716a4fed2af50a89d'),
    'a/77/0d': (6952960, 'e03278947362c6125910c9662ff71153cd487f22df61b8a9a8b23540b47227cb',
               '02b1adef3faa670201b8123755db748ec5dd4dd89f63d54af532d4ed0a228e75'),
    'a/7d/5e': (2971648, 'ecc30e8a0a2de3a0ecbe4209c24e465514964a4c35d77e0a33d27acfdaaf462c',
               'bb7880b1961230257485fe873a447da75e8e20a6b8bec66d76000bae2e0f6190'),
    'a/7f/1d': (5758976, 'ef6eec04f66491b2785db1fb4403db9f4e30c152de339ad16d0ff0a2635f1e53',
               '4080b209302db5c29675cb7a63dbadb90dd93a3db5fb50dc45b4b59f09d60263'),
    'a/83/50': (3299328, 'f8abe49463c675452e016103f07c0d8bf0374387524919d90e57ad4a472ec506',
               '63e9256c5618c9be2752c4d4bcdc062244419a70bb0d4c7c031bd4456f68b59f'),
}
TABLE, SLOT = 0x8000, 16


def normalized(data):
    """The bank with flagged slots' samples first; unchanged when they already are (or none is flagged)."""
    if not 0x8010 <= len(data) <= 64 << 20 or data[:4] != b'wp\x03\x00':
        raise ValueError('Not a v3 keysound bank')
    count, total, one, zero = struct.unpack_from('<4I', data, TABLE)
    start = TABLE + 16 + 16 * count
    if not 0 < count <= 2048 or one != 1 or zero or not 0 <= total <= len(data) - start:
        raise ValueError('Invalid keysound bank table')
    flagged = [False] * count
    for at in range(SLOT, TABLE, SLOT):
        sample = struct.unpack_from('<H', data, at + 10)[0]
        if sample >= count:
            raise ValueError('Keysound slot names a missing sample')
        if data[at + 2] & 0x40:
            flagged[sample] = True
    sizes, run = [], 0
    for k in range(count):
        offset, per, channels, rate = struct.unpack_from('<IIHH', data, TABLE + 16 + 16 * k)
        if offset != run or per <= 0 or per % 16 or rate <= 0 or channels not in (1, 2) or per > (total - run) // channels:
            raise ValueError('Invalid keysound sample record')
        sizes.append(per * channels)
        run += sizes[-1]
    if run != total:
        raise ValueError('Keysound sample sizes do not add up')
    if not any(flagged[next((k for k, f in enumerate(flagged) if not f), count):]):
        return data
    order = sorted(range(count), key=lambda k: not flagged[k])        # stable: flagged first, each in its order
    new = {old: k for k, old in enumerate(order)}
    out, run = bytearray(data), 0
    for k, old in enumerate(order):
        entry, was = TABLE + 16 + 16 * k, TABLE + 16 + 16 * old
        struct.pack_into('<I', out, entry, run)
        out[entry + 4:entry + 16] = data[was + 4:was + 16]
        source = start + struct.unpack_from('<I', data, was)[0]
        out[start + run:start + run + sizes[old]] = data[source:source + sizes[old]]
        run += sizes[old]
    for at in range(SLOT, TABLE, SLOT):
        struct.pack_into('<H', out, at + 10, new[struct.unpack_from('<H', data, at + 10)[0]])
    return bytes(out)


def fixed(name, data):
    """data, or its fixed form when it is the original of a bank the fix covers."""
    pin = FIXED.get(name)
    if not pin or len(data) != pin[0] or hashlib.sha256(data).hexdigest() != pin[1]:
        return data
    out = normalized(data)
    if hashlib.sha256(out).hexdigest() != pin[2]:
        raise ValueError('Keysound fix did not give the pinned result: ' + name)
    return out


def accepted(name, row):
    """The SHA256s a file recorded as row may have: the fixed one too for a bank the fix covers."""
    pin = FIXED.get(name)
    return (row['sha256'], pin[2]) if pin and row == {'bytes': pin[0], 'sha256': pin[1]} else (row['sha256'],)
