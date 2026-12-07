# pretix-tracking-scripts

[![PyPI version](https://badge.fury.io/py/pretix-tracking-scripts.svg)](https://pypi.org/project/pretix-tracking-scripts/)
[![License](https://img.shields.io/github/license/kiancross/pretix-tracking-scripts)](https://github.com/kiancross/pretix-tracking-scripts/blob/master/LICENSE)
[![codecov](https://codecov.io/gh/kiancross/pretix-tracking-scripts/graph/badge.svg?token=PHpYdVTJ3H)](https://codecov.io/gh/kiancross/pretix-tracking-scripts)

This plugin for [pretix](https://github.com/pretix/pretix) enables the addition of tracking scripts, including [Google Analytics](https://developers.google.com/analytics) and [Meta Pixel](https://www.facebook.com/business/tools/meta-pixel), to your store. Each script runs only after the visitor consents to it in pretix's cookie dialog, or for every visitor if the cookie dialog is turned off. Unlike the [official pretix solution](https://behind.pretix.eu/2019/02/02/trackers/), the plugin does not hide sensitive URLs.

## Installation

 1. Install the plugin:

    ```bash
    pip install pretix-tracking-scripts
    ```

 2. Enable the plugin on your event page.

 3. Once enabled, a new Settings link will appear in the event settings side-navigation bar. Use this to configure your tracking scripts:

     * Enter a Google Analytics Measurement ID.
     * Enter a Meta Pixel dataset ID.
    
    Tracking scripts are only included when a value is provided.

    By default, the scripts are left off pages that ask for payment details, because PCI DSS requires every script on such a page to be authorised and listed. If buyers never enter card details on your shop's own pages, for example because you take bank transfers only, or because your payment provider sends buyers to its own page, you can turn on **Add the scripts to payment pages**.

> [!IMPORTANT]
> This plugin requires pretix `2026.10.0` or newer, and sets no upper limit on the pretix version. It is intended to remain compatible with future pretix releases, and an upper limit would unnecessarily restrict where it can be used. The plugin has been explicitly tested with pretix `2026.10.0`. If you encounter any issues when using it with a later pretix release, please [open an issue](https://github.com/kiancross/pretix-tracking-scripts/issues/new) on this repository.

## Development

 1. Ensure you have a working [pretix development setup](https://docs.pretix.eu/en/latest/development/setup.html).

 2. Clone this repository.

 3. Install the plugin and dependencies:

    ```bash
    uv sync
    ```

If Pretix is not running within a virtual Python environment, or if your plugin and Pretix are operating in separate environments, you may want to install this plugin globally using the following command:

```bash
pip install -e .
```

### Code Styling

To automate code styling, run the following commands:

```bash
uv run ruff check --fix .
uv run ruff format .
```

### Automated Testing

To execute the automated tests, run the following command:

```bash
uv run pytest tests
```

The browser tests run the tracking scripts in Chromium, and are skipped if
Chromium is not installed. They download the two scripts from Google and Meta,
but answer every other request to Google and Meta themselves, so they send no
tracking data. To install Chromium, run the following command:

```bash
uv run playwright install --only-shell chromium
```
