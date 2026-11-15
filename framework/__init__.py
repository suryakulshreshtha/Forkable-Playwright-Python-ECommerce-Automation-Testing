"""The test automation framework that this course builds, layer by layer.

    framework/
        settings.py      configuration read from the environment and .env
        live_server.py   runs ForkMart inside the test process
        data/            test data: shoppers, addresses, cards, known products
        api/             a small client for ForkMart's REST API
        components/      page fragments that appear on several pages
        pages/           one page object per page of the store
        utils/           helpers: money parsing, screenshot comparison

Tests import from here; nothing in here imports from ``tests``. Keeping that
direction one-way is what lets a suite grow without turning into a knot.
"""
