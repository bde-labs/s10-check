import contextlib
import io
import json
import os
import random
import subprocess
import sys
import unittest
from unittest import mock

from s10_check import evaluate
from s10_check.cli import main


class S10Tests(unittest.TestCase):
    def run_main(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_help_short(self):
        self.assertEqual(self.run_main(['-h']), (0, 's10-check: check one saved S10 identifier\nusage: s10-check <file>\n', ''))

    def test_help_long(self):
        self.assertEqual(self.run_main(['--help']), self.run_main(['-h']))

    def test_help_not_sole(self):
        self.assertEqual(self.run_main(['-h', 'x']), (2, '', 'usage: s10-check <file>\n'))

    def test_zero_arguments(self):
        self.assertEqual(self.run_main([]), (2, '', 'usage: s10-check <file>\n'))

    def test_two_arguments(self):
        self.assertEqual(self.run_main(['a', 'b']), (2, '', 'usage: s10-check <file>\n'))

    def test_unknown_flag(self):
        self.assertEqual(self.run_main(['--verbose']), (2, '', 'usage: s10-check <file>\n'))

    def test_dash_prefix_is_usage(self):
        self.assertEqual(self.run_main(['-file']), (2, '', 'usage: s10-check <file>\n'))

    def test_single_dash_is_filename(self):
        with mock.patch('s10_check.cli.os.lstat', side_effect=FileNotFoundError):
            self.assertEqual(self.run_main(['-']), (1, 'error unreadable\n', ''))

    def test_usage_is_one_line_when_argument_has_newline(self):
        self.assertEqual(self.run_main(['-bad\nname']), (2, '', 'usage: s10-check <file>\n'))

    def test_help_ignores_columns(self):
        with mock.patch.dict(os.environ, {'COLUMNS': '40'}):
            a = self.run_main(['--help'])
        with mock.patch.dict(os.environ, {'COLUMNS': '80'}):
            self.assertEqual(a, self.run_main(['--help']))

    def test_missing_path(self):
        self.assertEqual(self.run_main(['missing-file']), (1, 'error unreadable\n', ''))

    def test_directory(self):
        self.assertEqual(self.run_main(['samples']), (1, 'error unreadable\n', ''))

    def test_symlink(self):
        with mock.patch('s10_check.cli.os.lstat', return_value=mock.Mock(st_mode=0o120777)), mock.patch('builtins.open') as opener:
            self.assertEqual(self.run_main(['samples/clean.txt']), (1, 'symlink: samples/clean.txt\n', ''))
            opener.assert_not_called()

    def test_symlink_newline_stays_one_line(self):
        path = 'bad\nname'
        with mock.patch('s10_check.cli.os.lstat', return_value=mock.Mock(st_mode=0o120777)):
            self.assertEqual(self.run_main([path]), (1, 'symlink: ' + json.dumps(path)[1:-1] + '\n', ''))

    def test_indicator_matrix(self):
        successes = 0
        for first in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            for second in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
                pair = first + second
                valid = first in 'ELMRUVCHBDNPZ' or (first == 'Q' and second in 'ABCDEFGHIJKLM') or (first == 'A' and second in 'VWXYZ') or pair in ('GA', 'GD')
                identifier = pair + '473124829KR'
                expected = 's10 ' + identifier + '\n' if valid else 'error bad-indicator\n'
                self.assertEqual(evaluate(identifier.encode()), expected, pair)
                successes += valid
        self.assertEqual(successes, 358)

    def test_each_result_digit(self):
        for value in ('EE000000005KR', 'EE000000080KR', 'EE000000059KR', 'EE000000028KR', 'EE000000147KR', 'EE000000076KR', 'EE000000045KR', 'EE000000014KR', 'EE000000093KR', 'EE000000062KR', 'EE000000031KR'):
            self.assertEqual(evaluate(value.encode()), 's10 ' + value + '\n')

    def test_letters_not_in_sum(self):
        for value in ('EE473124829US', 'CP473124829KR'):
            self.assertEqual(evaluate(value.encode()), 's10 ' + value + '\n')

    def test_reserved_edges(self):
        for pair in ('JA', 'JZ', 'KA', 'KZ', 'SA', 'SZ', 'TA', 'TZ', 'WA', 'WZ'):
            self.assertEqual(evaluate((pair + '473124829KR').encode()), 'error bad-indicator\n')

    def test_bilateral_edges_still_pass(self):
        for pair in ('EX', 'EZ', 'LZ', 'RZ', 'UZ', 'VZ', 'CZ', 'HX', 'HZ'):
            value = pair + '473124829KR'
            self.assertEqual(evaluate(value.encode()), 's10 ' + value + '\n')

    def subprocess_check(self, module, path, code, output):
        result = subprocess.run([sys.executable, '-B', '-m', module, path], capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, ''))

    def test_subprocess_package_clean(self):
        self.subprocess_check('s10_check', 'samples/clean.txt', 0, 's10 EE473124829KR\n')

    def test_subprocess_cli_clean(self):
        self.subprocess_check('s10_check.cli', 'samples/clean.txt', 0, 's10 EE473124829KR\n')

    def test_subprocess_package_failing(self):
        self.subprocess_check('s10_check', 'samples/failing.txt', 1, 'error bad-check\n')

    def test_subprocess_cli_failing(self):
        self.subprocess_check('s10_check.cli', 'samples/failing.txt', 1, 'error bad-check\n')

    def test_main_module_guard(self):
        for module in ('s10_check', 's10_check.cli'):
            self.subprocess_check(module, '--help', 0, 's10-check: check one saved S10 identifier\nusage: s10-check <file>\n')

    def test_seeded_fuzz(self):
        rng = random.Random(3124)
        for _ in range(4000):
            data = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 70)))
            line = evaluate(data)
            self.assertEqual(line.count('\n'), 1)
            body = data[:-1] if data.endswith(b'\n') else data
            if len(data) > 64:
                expected = 'error too-large\n'
            elif any(not (65 <= b <= 90 or 48 <= b <= 57) for b in body):
                expected = 'error bad-char\n'
            elif len(body) != 13:
                expected = 'error bad-length\n'
            else:
                continue
            self.assertEqual(line, expected)

    def test_permission_denied_is_unreadable(self):
        with mock.patch('s10_check.cli.os.lstat', return_value=mock.Mock(st_mode=0o100644)), mock.patch('builtins.open', side_effect=PermissionError):
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))


def add_case(name, data, expected):
    def test(self):
        self.assertEqual(evaluate(data), expected)
    setattr(S10Tests, 'test_' + name, test)


cases = {
    'too_large_65': (b'A' * 65, 'error too-large\n'),
    'sixty_four_letters_are_bad_length': (b'A' * 64, 'error bad-length\n'),
    'sixty_four_spaces_are_bad_char': (b' ' * 64, 'error bad-char\n'),
    'sixty_five_with_space_is_too_large': (b' ' + b'A' * 64, 'error too-large\n'),
    'trailing_lf_accepted': (b'EE473124829KR\n', 's10 EE473124829KR\n'),
    'no_lf_accepted': (b'EE473124829KR', 's10 EE473124829KR\n'),
    'second_lf_is_bad_char': (b'EE473124829KR\n\n', 'error bad-char\n'),
    'crlf_is_bad_char': (b'EE473124829KR\r\n', 'error bad-char\n'),
    'trailing_space_is_bad_char': (b'EE473124829KR ', 'error bad-char\n'),
    'empty_is_bad_length': (b'', 'error bad-length\n'),
    'lone_lf_is_bad_length': (b'\n', 'error bad-length\n'),
    'lowercase_is_bad_char': (b'ee473124829kr', 'error bad-char\n'),
    'hyphen_is_bad_char': (b'EE47312482-KR', 'error bad-char\n'),
    'space_is_bad_char': (b' ', 'error bad-char\n'),
    'twelve_chars_bad_length': (b'EE473124829K', 'error bad-length\n'),
    'fourteen_chars_bad_length': (b'EE473124829KRX', 'error bad-length\n'),
    'hyphen_beats_length': (b'EE47312482-K', 'error bad-char\n'),
    'digit_in_indicator_is_bad_class': (b'1E473124829KR', 'error bad-class\n'),
    'letter_in_serial_is_bad_class': (b'EE4731248A9KR', 'error bad-class\n'),
    'letter_in_check_is_bad_class': (b'EE47312482XKR', 'error bad-class\n'),
    'digit_in_country_is_bad_class': (b'EE473124829K1', 'error bad-class\n'),
    'class_beats_indicator': (b'J1473124829KR', 'error bad-class\n'),
    'class_beats_check': (b'EE47312482XKR', 'error bad-class\n'),
    'bad_check_sample': (b'EE123456786KR', 'error bad-check\n'),
    'indicator_beats_bad_check': (b'JA123456786KR', 'error bad-indicator\n'),
    'gb_right_digit_still_bad_indicator': (b'GB000000005KR', 'error bad-indicator\n'),
    'qn_bad_indicator': (b'QN123456785KR', 'error bad-indicator\n'),
    'sixty_four_letters_plus_lf_is_too_large': (b'A' * 64 + b'\n', 'error too-large\n'),
}
for name, value in {
    'worked_example': 'EE473124829KR', 'fictitious_ee': 'EE123456785KR',
    'fictitious_rr': 'RR876543216ER', 'fictitious_va': 'VA456789015KG',
    'fictitious_cp': 'CP654321092GM', 'fictitious_cv': 'CV010000155UA',
    'remainder_0_digit_5': 'EE000000005KR', 'ga_remainder_0': 'GA000000005KR',
    'remainder_1_digit_0': 'EE000000080KR', 'remainder_6_digit_5': 'EE000000045KR',
}.items():
    cases[name] = (value.encode(), 's10 ' + value + '\n')
for name, (data, expected) in cases.items():
    add_case(name, data, expected)
