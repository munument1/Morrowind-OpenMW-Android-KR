#!/usr/bin/env python3
"""Package KR15 Android translation from pinned, already published archives.
No original game masters, Windows executables, or new assets are copied.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ANDROID_SHA = '98ba6e161a9b45107c3bb72b4a76d701e0ae1635704d7546423426a03eee7c2d'
WINDOWS_SHA = 'a19d19fb7dd85ef490b33034441caeba6f0d9b1c79c204717354ba5b5f49e853'
OLD_ESP = '571683041b5b43f3a7d5c370f01dd6d8976de12c634c32c9ec00692a3d9ec682'
MEMBER = 'Morrowind_Korean_ReTranslation/Morrowind_Korean_ReTranslation.esp'
ASSET = 'OpenMW-Android-0.51.0-20-Korean-Data-KR15.zip'
NOTE = 'KR15-ANDROID-UPGRADE.txt'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(data):
    pos = 0
    while pos < len(data):
        require(pos + 16 <= len(data), 'Truncated TES3 record header')
        n = struct.unpack_from('<I', data, pos + 4)[0]
        end = pos + 16 + n
        require(end <= len(data), 'Truncated TES3 record')
        yield data[pos:end]
        pos = end


def fields(record):
    pos = 16
    while pos < len(record):
        require(pos + 8 <= len(record), 'Truncated TES3 subrecord header')
        tag, n = struct.unpack_from('<4sI', record, pos)
        end = pos + 8 + n
        require(end <= len(record), 'Truncated TES3 subrecord')
        yield tag, record[pos + 8:end]
        pos = end


def verify_delta(old, new):
    a, b = list(records(old)), list(records(new))
    require(len(b) == len(a) + 3, 'Expected exactly three additional records')
    require(a[0][:4] == b[0][:4] == b'TES3', 'Missing TES3 header')
    require(a[0][:16] == b[0][:16], 'TES3 record header changed')
    af, bf = list(fields(a[0])), list(fields(b[0]))
    require(len(af) == len(bf), 'TES3 field count changed')
    for (tag, x), (tag2, y) in zip(af, bf):
        require(tag == tag2, 'TES3 field order changed')
        if tag == b'HEDR':
            require(len(x) == len(y) == 300 and x[:296] == y[:296], 'HEDR metadata changed')
            require(struct.unpack_from('<I', x, 296)[0] == len(a) - 1, 'Old header count mismatch')
            require(struct.unpack_from('<I', y, 296)[0] == len(b) - 1, 'New header count mismatch')
        else:
            require(x == y, 'Unexpected TES3 header field change')
    edited = 0
    for x, y in zip(a[1:], b[1:len(a)]):
        if x == y:
            continue
        require(x[:4] == y[:4] == b'INFO' and x[8:16] == y[8:16], 'Unexpected existing record change')
        xf, yf = list(fields(x)), list(fields(y))
        require(len(xf) == len(yf), 'INFO field count changed')
        require(dict(xf).get(b'INAM', b'').rstrip(b'\0') == b'13458304612612714556', 'Unexpected dialogue identity')
        for (tag, before), (tag2, after) in zip(xf, yf):
            require(tag == tag2, 'INFO field order changed')
            if tag == b'NAME':
                old_text = '그 괴물을 @막아야# 하네.'.encode()
                new_text = '@그 짐승을 막아야 한다#.'.encode()
                require(before.count(old_text) == 1 and before.replace(old_text, new_text) == after, 'Unexpected dialogue edit')
            else:
                require(before == after, 'Non-response INFO field changed')
        edited += 1
    require(edited == 1, 'Expected one changed Bloodmoon response')
    moon, weapon, clothing = b[len(a):]
    mf = dict(fields(moon))
    require(moon[:4] == b'SCPT' and mf[b'SCHD'][:32].rstrip(b'\0').lower() == b'bloodmoonscript', 'Missing Bloodmoon script')
    require(mf[b'SCDT'] == b'' and b'if ( doOnce == 1 )' in mf[b'SCTX'] and b'TurnMoonRed' in mf[b'SCTX'], 'Unexpected moon script')
    for record, tag, ident, name in (
        (weapon, b'WEAP', b'chitin shortsword', '키틴 소검'),
        (clothing, b'CLOT', b'common_shoes_01', '평범한 신발'),
    ):
        ff = dict(fields(record))
        require(record[:4] == tag and ff[b'NAME'].rstrip(b'\0').lower() == ident, 'Unexpected item identity')
        require(ff[b'FNAM'].rstrip(b'\0').decode('utf-8') == name, 'Unexpected Korean item name')
    return {'old_records': len(a) - 1, 'new_records': len(b) - 1,
            'changed_existing_info': edited, 'added_records': ['bloodmoonScript', 'chitin shortsword', 'common_shoes_01']}


def open_verified(path, digest):
    require(sha(path.read_bytes()) == digest, 'Unexpected source SHA-256: ' + path.name)
    z = ZipFile(path)
    names = z.namelist()
    require(z.testzip() is None and len(names) == len(set(n.casefold() for n in names)), 'Invalid or duplicate archive entries')
    require(all(not n.startswith(('/', '\\')) and '..' not in n.replace('\\', '/').split('/') for n in names), 'Unsafe ZIP member')
    return z


def build(android, windows, output):
    output.mkdir(parents=True, exist_ok=True)
    target = output / ASSET
    with open_verified(android, ANDROID_SHA) as a, open_verified(windows, WINDOWS_SHA) as w:
        old = a.read(MEMBER)
        require(sha(old) == OLD_ESP, 'Unexpected Android KR14 ESP')
        new = w.read('payload/mods/' + MEMBER)
        report = verify_delta(old, new)
        note = ('OpenMW Android 0.51.0-20 KR15\n'
                'Windows KR13.2.3의 블러드문 대화와 세쿤다 색상, 키틴 소검 및 평범한 신발 수정 반영.\n'
                '기존 Android 폰트, CEL/TOP/MRK, 음성·영상 자막 및 다른 데이터 파일은 그대로 보존합니다.\n'
                '세이브·설정·데이터를 백업한 뒤 KR15 APK와 함께 설치하세요.\n'
                'PFP 사용자는 별도 PFP 5.0.7-kr1.4 번역을 적용하세요.\n'
                '실기기 설치, 전체 퀘스트 및 렌더링 검증은 별도입니다.\n').encode('utf-8')
        require(NOTE not in a.namelist(), 'Unexpected existing upgrade note')
        expected = {}
        with ZipFile(target, 'x', ZIP_DEFLATED, compresslevel=9) as z:
            for info in a.infolist():
                data = new if info.filename == MEMBER else a.read(info)
                expected[info.filename] = sha(data)
                z.writestr(info, data)
            z.writestr(NOTE, note)
            expected[NOTE] = sha(note)
        with ZipFile(target) as z:
            require(z.testzip() is None and set(z.namelist()) == set(expected), 'Output ZIP integrity failed')
            require(all(sha(z.read(n)) == digest for n, digest in expected.items()), 'Output payload mismatch')
            for info in a.infolist():
                actual = z.getinfo(info.filename)
                require(all(getattr(info, k) == getattr(actual, k) for k in ('date_time', 'external_attr', 'comment', 'extra')), 'Archive metadata changed')
        report.update({'status': 'PASS', 'android_sha256': ANDROID_SHA, 'windows_sha256': WINDOWS_SHA,
                       'old_esp_sha256': sha(old), 'new_esp_sha256': sha(new),
                       'output_sha256': sha(target.read_bytes()), 'other_android_members_unchanged': True,
                       'physical_device_tested': False})
    (output / (ASSET + '.sha256')).write_text(report['output_sha256'] + '  ' + ASSET + '\n')
    (output / 'KR15-DATA-QA.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--android', required=True, type=Path)
    p.add_argument('--windows', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    build(args.android, args.windows, args.output)
