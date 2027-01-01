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
    for p in plan: print('L%d R%d C%d -> 0x%04X' % p)
    if dry: return
    d = dev()
    for p in plan: set_key(d, *p)
    print('ok', len(plan))
if __name__ == '__main__': main()
