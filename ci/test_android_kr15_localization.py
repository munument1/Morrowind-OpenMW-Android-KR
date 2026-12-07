import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / 'source/app/src/main'
RES = MAIN / 'res'


class KR15LocalizationTests(unittest.TestCase):
    def test_all_locales_complete(self):
        def parse(paths):
            result = {}
            for p in paths:
                for element in ET.parse(p).getroot():
                    if element.tag in ('string', 'string-array'):
                        name = element.attrib['name']
                        self.assertNotIn(name, result, str(p))
                        result[name] = element
            return result
        base = parse([RES / 'values/strings.xml', RES / 'values/launcher_preferences.xml'])
        for lang in ['de', 'fr', 'pl', 'ru', 'sv', 'ko']:
            paths = [RES / ('values-' + lang) / n for n in ('strings.xml', 'launcher_preferences.xml')]
            if lang == 'ko':
                paths.append(RES / 'values-ko/groundcover_051.xml')
            locale = parse(paths)
            for key, item in base.items():
                if item.tag == 'string' and item.attrib.get('translatable') != 'false':
                    self.assertIn(key, locale, (lang, key))
                    original = re.findall(r'%\d+\$[a-zA-Z.]', ''.join(item.itertext()))
                    translated = re.findall(r'%\d+\$[a-zA-Z.]', ''.join(locale[key].itertext()))
                    # Preserve format argument identity, not localized order.
                    self.assertEqual(sorted(original), sorted(translated), (lang, key))
            for key in ('pref_right_look_entries', 'pref_left_move_entries', 'gs_best_attack_mode_entries'):
                self.assertIn(key, locale)
                self.assertEqual(len(base[key]), len(locale[key]), (lang, key))

    def test_cheat_locale_keys_and_placeholders(self):
        folder = MAIN / 'cheats-assets/cheats/l10n/OMWCheats'
        def read(lang):
            return dict(re.findall(r'^(\w+):\s*(.*)$', (folder / (lang + '.yaml')).read_text(encoding='utf-8'), re.M))
        en, ko = read('en'), read('ko')
        self.assertEqual(set(en), set(ko))
        for key in en:
            self.assertEqual(re.findall(r'\{\w+\}', en[key]), re.findall(r'\{\w+\}', ko[key]))

    def test_native_and_source_pins(self):
        cmake = (ROOT / 'source/buildscripts/CMakeLists.txt').read_text()
        native = (ROOT / 'ci/build-korean-native-kr15.sh').read_text()
        self.assertIn('apply-android-best-attack.py', cmake)
        self.assertIn('apply-android-best-attack.py', native)
        for n in range(1, 20):
            self.assertRegex(native, rf'/0{n:03d}-')
        self.assertIn('0.51.0-20-KR15', (ROOT / 'source/app/build.gradle').read_text())


if __name__ == '__main__':
    unittest.main()
