import os
import subprocess
import sys

import pytest
from django.contrib.auth.models import User
from playwright.sync_api import sync_playwright

from workbench.models import RoleChoices, UserProfile


def create_user(username, role):
    user = User.objects.create_user(username=username, password="Browser123!")
    UserProfile.objects.create(user=user, role=role)
    return user


@pytest.mark.django_db(transaction=True)
def test_real_browser_clerk_reviewer_and_analyst_journey(live_server):
    create_user("browser-clerk", RoleChoices.CLERK)
    create_user("browser-reviewer", RoleChoices.REVIEWER)
    create_user("browser-analyst", RoleChoices.ANALYST)

    env = os.environ.copy()
    env["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
    worker = subprocess.Popen(
        [sys.executable, "manage.py", "run_extraction_worker"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(live_server.url + "/login/")
            page.fill('input[name="username"]', "browser-clerk")
            page.fill('input[name="password"]', "Browser123!")
            page.click('button[type="submit"]')
            page.goto(live_server.url + "/upload/")
            page.set_input_files('input[type="file"]', "fixtures/pdfs/correction-example.pdf")
            page.click('button[type="submit"]')
            page.wait_for_url("**/documents/**")
            assert "receipt" in page.url or "Document status" in page.text_content("body")

            page.goto(live_server.url + "/logout/")

            page.goto(live_server.url + "/login/")
            page.fill('input[name="username"]', "browser-reviewer")
            page.fill('input[name="password"]', "Browser123!")
            page.click('button[type="submit"]')
            page.goto(live_server.url + "/review/")
            assert "Needs review" in page.text_content("body") or "No documents" in page.text_content("body")

            page.goto(live_server.url + "/logout/")
            page.goto(live_server.url + "/login/")
            page.fill('input[name="username"]', "browser-analyst")
            page.fill('input[name="password"]', "Browser123!")
            page.click('button[type="submit"]')
            page.goto(live_server.url + "/error-analysis/")
            assert "Error Analysis" in page.text_content("body")

            browser.close()
    finally:
        worker.terminate()
        worker.wait(timeout=10)
