import datetime
import os
import unittest
from unittest.mock import patch

from PIL import Image
from selenium.webdriver.chrome.options import Options

from simple_bank_korea.browser import create_chrome_driver
from simple_bank_korea.hana.crawler import (
    _build_account_digit_map,
    _get_inquiry_start_date,
    _load_account_digit_templates,
)


class HanaRegressionTestCase(unittest.TestCase):
    def test_account_templates_are_mapped_to_the_digits_they_contain(self):
        assets_dir = os.path.join(
            os.path.dirname(__file__),
            'simple_bank_korea',
            'hana',
            'assets',
            'account',
        )

        templates = _load_account_digit_templates(assets_dir)

        self.assertEqual(set(templates), set('123456789'))
        for digit in range(1, 9):
            expected = Image.open(os.path.join(assets_dir, f'{digit + 1}.png'))
            self.assertEqual(templates[str(digit)].tobytes(), expected.tobytes())
        expected_nine = Image.open(os.path.join(assets_dir, '0.png'))
        self.assertEqual(templates['9'].tobytes(), expected_nine.tobytes())

    def test_account_digit_map_replaces_a_false_nine_and_finds_zero(self):
        key_size = 4
        values = [200, 10, 20, 30, 40, 50, 60, 70, 80, 95, 90, 220]
        keypad = Image.new('RGB', (len(values) * key_size, key_size))
        keys = []
        for index, value in enumerate(values):
            left = index * key_size
            keypad.paste(
                Image.new('RGB', (key_size, key_size), (value, value, value)),
                (left, 0),
            )
            keys.append({
                'name': '',
                'xpoints': [left, left + key_size, left + key_size, left],
                'ypoints': [0, 0, key_size, key_size],
            })

        templates = {
            str(digit): Image.new(
                'RGB',
                (key_size, key_size),
                (digit * 10, digit * 10, digit * 10),
            )
            for digit in range(1, 10)
        }

        digit_map = _build_account_digit_map(keypad, keys, templates, threshold=15)

        self.assertEqual(set(digit_map), set('0123456789'))
        self.assertEqual(digit_map['0']['center_x'], 9 * key_size + key_size / 2)
        self.assertEqual(digit_map['9']['center_x'], 10 * key_size + key_size / 2)

    def test_inquiry_start_is_clamped_to_the_bank_minimum(self):
        end_dt = datetime.datetime(2026, 8, 31, 10, 30)

        start_dt = _get_inquiry_start_date(end_dt, 9999, '2024-09-01')

        self.assertEqual(start_dt, datetime.datetime(2024, 9, 1))

    def test_inquiry_start_keeps_a_shorter_requested_range(self):
        end_dt = datetime.datetime(2026, 8, 31, 10, 30)

        start_dt = _get_inquiry_start_date(end_dt, 30, '2024-09-01')

        self.assertEqual(start_dt, end_dt - datetime.timedelta(days=30))

    def test_negative_days_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'zero or greater'):
            _get_inquiry_start_date(
                datetime.datetime(2026, 8, 31),
                -1,
                '2024-09-01',
            )


class BrowserDriverRegressionTestCase(unittest.TestCase):
    @patch('simple_bank_korea.browser.webdriver.Chrome')
    @patch('simple_bank_korea.browser.Service')
    @patch('simple_bank_korea.browser.ChromeDriverManager')
    @patch('simple_bank_korea.browser.os.path.exists', return_value=False)
    def test_installed_chrome_uses_the_chrome_driver_manager(
        self,
        _exists,
        manager_class,
        service_class,
        webdriver_class,
    ):
        manager_class.return_value.install.return_value = '/driver'

        with patch.dict(os.environ, {}, clear=True):
            create_chrome_driver(Options())

        manager_class.assert_called_once_with()
        service_class.assert_called_once_with('/driver')
        webdriver_class.assert_called_once()

    @patch('simple_bank_korea.browser.webdriver.Chrome')
    @patch('simple_bank_korea.browser.Service')
    @patch('simple_bank_korea.browser.ChromeDriverManager')
    def test_explicit_system_paths_skip_driver_download(
        self,
        manager_class,
        service_class,
        webdriver_class,
    ):
        options = Options()

        with patch.dict(
            os.environ,
            {
                'CHROME_BIN': '/usr/bin/chromium',
                'CHROMEDRIVER_PATH': '/usr/bin/chromedriver',
            },
            clear=True,
        ):
            create_chrome_driver(options)

        self.assertEqual(options.binary_location, '/usr/bin/chromium')
        manager_class.assert_not_called()
        service_class.assert_called_once_with('/usr/bin/chromedriver')
        webdriver_class.assert_called_once()


if __name__ == '__main__':
    unittest.main()
