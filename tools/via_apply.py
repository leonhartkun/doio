"""按 keymaps/jianying-v1.json 写入 DOIO（VIA raw HID 0x05 set_keycode）。
用法: python -I tools/via_apply.py keymaps/jianying-v1.json [--dry-run]
还原: python -I tools/via_apply.py --restore <原始备份.json>
需先退出 VIA 应用，避免同时占用设备。不刷固件、不改宏。"""
import hid, json, sys
def dev():
    d = hid.device()
    d.open_path(next(x['path'] for x in hid.enumerate(0xD010, 0x1601) if x['usage_page'] == 0xFF60))
    return d
def cmd(d, *b):
    d.write(bytes([0] + list(b) + [0] * (32 - len(b)))); return d.read(32, 1000)
def set_key(d, l, r, c, kc):
    resp = cmd(d, 0x05, l, r, c, kc >> 8, kc & 0xFF)
    assert resp[0] == 0x05, resp
    got = cmd(d, 0x04, l, r, c); assert (got[4] << 8 | got[5]) == kc, (l, r, c, hex(kc))
def set_enc(d, l, i, cw, kc):
    assert cmd(d, 0x15, l, i, cw, kc >> 8, kc & 0xFF)[0] == 0x15
    got = cmd(d, 0x14, l, i, cw); assert (got[4] << 8 | got[5]) == kc, (l, i, cw, hex(kc))
def main():
    a = sys.argv[1:]; dry = '--dry-run' in a
    if a[0] == '--restore':
        o = json.load(open(a[1])); k = o['keymap_raw']
        plan = [(l, r, c, k[2*(l*20+r*5+c)] << 8 | k[2*(l*20+r*5+c)+1]) for l in range(o['layers']) for r in range(4) for c in range(5)]
    else:
        m = json.load(open(a[0])); plan = []
        for l, rows in m['layers'].items():
            for r, row in enumerate(rows):
                for c, v in enumerate(row):
                    if v != 'keep': plan.append((int(l), r, c, int(v, 16)))
    enc = []
    if a[0] != '--restore' and isinstance(m.get('encoders'), dict):
        for l, es in m['encoders'].items():
            if l == 'note': continue
            for i, (ccw, cw) in es.items():
                enc += [(int(l), int(i), 0, int(ccw, 16)), (int(l), int(i), 1, int(cw, 16))]
    elif a[0] == '--restore':
        for k_, v in o['encoders'].items():
            if v is not None and int(k_.split(':')[1]) < 3:
                l, i, cw = map(int, k_.split(':')); enc.append((l, i, cw, v))
    for p in plan: print('L%d R%d C%d -> 0x%04X' % p)
    for e in enc: print('ENC L%d #%d %s -> 0x%04X' % (e[0], e[1], 'cw' if e[2] else 'ccw', e[3]))
    if dry: return
    d = dev()
    for p in plan: set_key(d, *p)
    for e in enc: set_enc(d, *e)
    print('ok', len(plan), len(enc))
if __name__ == '__main__': main()
