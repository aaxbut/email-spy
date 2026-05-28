import base64
import os
import shutil
import logging
from datetime import datetime
import dateutil.parser
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from django.conf import settings
from django.core.files import File
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from apps.core.decorators import extended_shared_task


from apps.emails.models import Thread, Email, EmailMetadata, Label

logger = logging.getLogger(__name__)
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def capture_screen_shot(path, email_id):
    s = Service("/usr/local/bin/chromedriver")

    screenshot_config = {
        'captureBeyondViewport': True,
        'fromSurface': True
    }

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument('--start-maximized')
    options.enable_mobile = True
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    mobile_emulation = {"deviceName": "iPhone 6"}
    options.add_experimental_option("mobileEmulation", mobile_emulation)
    driver = webdriver.Chrome(options=options, service=s)
    driver.get(f'file:{path}')
    base_64_png = driver.execute_cdp_cmd('Page.captureScreenshot', screenshot_config)
    file_path = f"/tmp/{email_id}.png"
    with open(file_path, "wb") as fh:
        fh.write(base64.urlsafe_b64decode(base_64_png['data']))
    return file_path

def trash(path):
    os.remove(path)

def clear_temp_folder():
    for obj in os.scandir(path='/tmp/'):
        if obj.is_file():
            try:
                os.remove(obj.path)
            except Exception as e:
                pass
        if obj.is_dir():
            shutil.rmtree(obj.path)

def get_messages_ids(service):
    complete = False
    nextPageToken = None
    messages_ids = []
    while not complete:
        results = service.users().messages().list(userId="me", pageToken=nextPageToken).execute()
        nextPageToken = results.get('nextPageToken')
        for item in results.get('messages', []):
            messages_ids.append(item.get('id'))
        if not nextPageToken:
            complete = True
    return messages_ids


@extended_shared_task()
def email_spy():
    creds = Credentials.from_authorized_user_info(settings.GMAIL_API_TOKEN, SCOPES)
    creds.refresh(Request())
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    email_ids = get_messages_ids(service=service)
    for email_id in email_ids:
        result = service.users().messages().get(userId='me', id=email_id).execute()
        label_ids = result.get("labelIds", [])
        payload = result.get('payload', {})
        thread_id = result.get('threadId', None)
        internal_date = result.get('internalDate', f'{datetime.now()}')
        snippet = result.get('snippet', None)
        headers = payload.get('headers', None)
        thread, _ = Thread.objects.get_or_create(thread_id=thread_id)
        thread.snippet += f'-- {snippet} --'
        thread.save()
        sent_date = datetime.now()
        sent_from = 'NotFoundValue'
        sent_to = 'NotFoundValue'
        sent_subject = 'NotFoundValueSubject'
        if isinstance(internal_date, str):
            internal_date = datetime.fromtimestamp(int(internal_date) / 1000)

        for header in headers:
            if header.get('name') == 'Date':
                sent_date = dateutil.parser.parse(header.get('value', datetime.now()))
            if header.get('name') == 'From':
                sent_from = header.get('value', None)
            if header.get('name') == 'To':
                sent_to = header.get('value', None)
            if header.get('name') == 'Subject':
                sent_subject = header.get('value', None)
        email_message, created = Email.objects.get_or_create(
            thread=thread,
            email_id=email_id,
            internal_date=internal_date,
            received_at=sent_date,
            sent_to=sent_to
        )
        if not created:
            continue
        for label in label_ids:
            name, _ = Label.objects.get_or_create(name=label)
            email_message.labels.add(name)
        email_message.sent_from = sent_from
        email_message.save()
        for part in payload.get('parts', []):
            mime_type = part.get('mimeType')
            if mime_type and mime_type in ['text/html', ]:
                headers = part.get('headers')
                for header in headers:
                    if header.get('name') == 'Content-Transfer-Encoding' and header.get('value') == 'quoted-printable':
                        body = part.get('body', {}).get('data')
                        decoded = base64.urlsafe_b64decode(body).decode()
                        file_path = f'/tmp/{email_id}.html'
                        with open(file_path, 'w') as f:
                            f.write(decoded)
                        logger.info(f'Email id : {email_id}, file path : {file_path}')
                        screen_shot_file_path = capture_screen_shot(file_path, email_id)

                        email_meta = EmailMetadata(
                            email=email_message,
                            screenshot=File(open(f'{screen_shot_file_path}', 'rb')),
                            email_body=decoded,
                            raw=part,
                            content_type=mime_type,
                            subject=sent_subject
                        )
                        email_meta.save()

                        for path in [file_path, screen_shot_file_path]:
                            trash(path)
    clear_temp_folder()
