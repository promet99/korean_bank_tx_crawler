from __future__ import annotations

import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


BRAVE_PATH = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'


def create_chrome_driver(options: Options) -> webdriver.Chrome:
    """Create a Chrome-compatible driver for the selected browser binary."""
    chrome_binary = os.environ.get('CHROME_BIN')
    using_brave = False

    if chrome_binary:
        options.binary_location = chrome_binary
        using_brave = 'brave' in chrome_binary.lower()
    elif os.path.exists(BRAVE_PATH):
        options.binary_location = BRAVE_PATH
        using_brave = True

    driver_path = os.environ.get('CHROMEDRIVER_PATH')
    if driver_path:
        service = Service(driver_path)
    else:
        manager = (
            ChromeDriverManager(chrome_type='brave')
            if using_brave
            else ChromeDriverManager()
        )
        service = Service(manager.install())

    return webdriver.Chrome(service=service, options=options)
