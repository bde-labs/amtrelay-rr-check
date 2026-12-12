import contextlib
import io
import subprocess
import sys
import unittest
from unittest.mock import patch

from amtrelay_rr_check.cli import check_bytes, main


class CheckTests(unittest.TestCase):
    def cases(self, records, expected=None):
        for record in records:
            with self.subTest(record=record):
                self.assertEqual(check_bytes(record.encode()), expected)

    def test_clean_with_and_without_prefix(self):
        self.cases(['AMTRELAY 10 0 1 192.0.2.50', '10 0 0 .', 'amtrelay 255 1 3 relay.example.'])

    def test_clean_leading_zeros_and_max(self):
        self.cases(['010 0 000 .', '255 1 0 .'])

    def test_clean_ipv4_decimal_leading_zeros(self):
        self.cases(['10 0 1 192.0.2.010', '10 0 1 192.000.002.001'])

    def test_clean_ipv6_forms(self):
        self.cases(['10 0 2 ' + x for x in ['::', '::1', '2001:DB8::8:800:200C:417A', '::FFFF:192.0.2.50', '::192.0.2.010', '2001:db8::192.0.2.1', '0:0:0:0:0:0:0:1', '0:0:0:0:0:0:192.0.2.1']])

    def test_clean_name_relative_absolute_and_long(self):
        self.cases(['10 0 3 ' + x for x in ['relay.example.', 'relay.example', '.', 'a--b.example.', '.'.join(['a' * 63] * 20) + '.']])

    def test_clean_tabs_crlf_spaces_and_no_newline(self):
        self.cases([' \tAMTRELAY\t10 0 1\t  \t192.0.2.50 \t\r\n', 'AMTRELAY\t10 0 1\t  \t192.0.2.50'])

    def invoke(self, args):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, 'argv', ['cmd'] + args), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main()
        return status, out.getvalue(), err.getvalue()

    def test_usage_missing_extra_and_newline_arg(self):
        for args in [[], ['a\nb', 'c']]:
            self.assertEqual(self.invoke(args), (2, '', 'usage\n'))

    def test_unreadable_missing_and_directory(self):
        for path in ['missing\npath', 'missing-path', '.', '-h']:
            self.assertEqual(self.invoke([path]), (2, '', 'unreadable\n'))
        with patch('amtrelay_rr_check.cli.os.open', side_effect=OSError):
            self.assertEqual(self.invoke(['x']), (2, '', 'unreadable\n'))
        with patch('amtrelay_rr_check.cli.os.open', return_value=42), patch('amtrelay_rr_check.cli.os.read', side_effect=OSError), patch('amtrelay_rr_check.cli.os.close', side_effect=OSError):
            self.assertEqual(self.invoke(['x']), (2, '', 'unreadable\n'))
        with patch('amtrelay_rr_check.cli.os.open', return_value=42), patch('amtrelay_rr_check.cli.os.read', side_effect=[b'10 0 0 .', b'']), patch('amtrelay_rr_check.cli.os.close', side_effect=OSError):
            self.assertEqual(self.invoke(['x']), (0, '', ''))

    def test_too_long_beats_nul(self):
        self.assertEqual(check_bytes(b'\0' + b'a' * 4096), 'too-long')
        self.assertEqual(check_bytes(b'A' * 4096), 'bad-type')
        self.assertEqual(check_bytes(b'1' * 4096), 'bad-shape')

    def test_bad_encoding_nul_and_non_utf8(self):
        for data in [b'10 0 0 \0', b'\xff']:
            self.assertEqual(check_bytes(data), 'bad-encoding')

    def test_bad_shape_lines_bom_parens_and_count(self):
        self.cases(['999 0 0 . extra', '10 0 0 . ;', '( 10 0 0 .', '', '\n', '10 0 0 .\n10 0 0 .', '\r', '\ufeff10 0 0 .', '10 0 0 .\rX', 'AMTRELAY AMTRELAY 10 0 0 .', 'AMTRELAY'], 'bad-shape')

    def test_bad_type_word_and_relay_type(self):
        self.cases(['FOO 10 0 0 .', 'A A A A', 'FOO', '10 0 128 .', '10 0 0128 .', '10 0 255 .', '10 0 ipv4 .'], 'bad-type')

    def test_bad_precedence_wins(self):
        self.cases(['256 0 0 .', '0255 0 0 .', 'AMTRELAY AMTRELAY 0 0 .', '10\ufeff 0 0 .', '999 2 999 .'], 'bad-precedence')

    def test_bad_dbit(self):
        self.cases(['10 2 0 .', '10 00 0 .', '10 2 9 nope'], 'bad-dbit')

    def test_unknown_type_skips_relay(self):
        self.cases(['AMTRELAY 10 0 9 relay.example.', '10 0 4 !!!', '10 0 007 .', '10 0 127 .'], 'unknown-type')
        self.cases(['10 0 4'], 'bad-shape')

    def test_bad_relay_type0_and_ipv4(self):
        self.cases(['10 0 0 192.0.2.50', '10 0 0 ..', '10 0 0 .;', '10 0 1 192.0.2.256', '10 0 1 192.0.2', '10 0 1 192.0.2.1.2', '10 0 1 192.0.2.0256'], 'bad-relay')

    def test_bad_relay_ipv6(self):
        self.cases(['10 0 2 ' + x for x in [':::', 'fe80::1%eth0', '::1/64', '[::1]', '1:2:3:4:5:6:7:8::', '1:2:3:4:5:6:7', '1::2::3', '::192.0.2.256', '::192.0.2.0255']], 'bad-relay')

    def test_bad_relay_name(self):
        self.cases(['10 0 3 ' + x for x in ['3relay.example.', 'relay-.example.', '-relay.example.', 'relay..example.', '.relay.example.', 'relay_example.', 'a' * 64]], 'bad-relay')

    def test_vertical_tab_is_not_a_separator(self):
        self.cases(['10\v0 0 .'], 'bad-shape')
        self.cases(['10\v0 0 0 .'], 'bad-precedence')
        self.cases(['10 0 0 .\v'], 'bad-relay')

    def test_commands_match_on_samples(self):
        for path in ['samples/clean.txt', 'samples/failing.txt']:
            with open(path, 'rb') as sample:
                result = check_bytes(sample.read())
            expected = b'' if result is None else ('error ' + result + '\n').encode()
            for module in ['amtrelay_rr_check', 'amtrelay_rr_check.cli']:
                process = subprocess.run([sys.executable, '-B', '-m', module, path], capture_output=True, check=False)
                self.assertEqual((process.returncode, process.stdout, process.stderr), (0 if result is None else 1, expected, b''))


if __name__ == '__main__':
    unittest.main()
