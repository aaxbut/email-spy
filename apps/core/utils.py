import logging
import zipfile
import json
from urllib.parse import urlparse
from django.core.files import File

import os

from apps.funnels.models import (
    Domain,
    Brand,
    Country,
    Campaign,
    Page,
    Funnel,
    Subscription,
)
logger = logging.getLogger(__name__)

def get_name_url(urls: set):
    parsed_data = dict()
    for item in urls:
        if not "https://" in item:
            continue
        try:
            urlparse(item)
        except Exception as e:
            logger.info(f'Error parsing url: {item} {e}')
            continue
        parsed_data['domain'] = urlparse(item).hostname
        parsed_data['brand'] = urlparse(item).path.replace('/', '')
        parsed_data['url'] = urlparse(item).geturl()
        break
    return parsed_data.get('domain'), parsed_data.get('brand'), parsed_data.get('url')

# f = Path('success/6b6a19ed-58d6-49a0-93b3-d82139b580b9.zip')
def check_folders(tree_path):
    funnels_patches = []
    for folder, _, _ in os.walk(tree_path):
        try:
            with open(os.path.join(folder, 'result.json'), 'rb') as f:
                _ = json.load(f)
                funnels_patches.append(folder)
                print(f'Folder: {folder}')
        except Exception as e:
            continue
    return funnels_patches

def upload_funnel(file_path):
    # if file_path.exists():
    funnel_zip = zipfile.ZipFile(file_path, 'r')
    funnel_zip_path = f'/tmp/{funnel_zip.filename}'
    funnel_zip.extractall(path=funnel_zip_path)
    logger.info(f'Path :: {funnel_zip_path}')

    funnels_patches = check_folders(funnel_zip_path)
    for folder in funnels_patches:
        logger.info(f'Folder :: {folder}')
        with open(os.path.join(funnel_zip_path, folder, 'result.json'), 'rb') as f:
            result = json.load(f)
            logger.info(f'Result data :: {result}')
            urls = result.get('urls')
            web_funnel_is_done = result.get('is_done')
            domain, brand, starting_url = get_name_url(urls)
            logger.info(f'URL :: {starting_url}')
            logger.info(f'Domain :: {domain}')
            logger.info(f'Brand :: {brand}')
            try:
                final_result = result.get('final_result')
                logger.info(f'Final result :: {final_result}')
                final_result = json.loads(final_result)
            except Exception as e:
                logger.info(f'Error :: {e}')
                final_result = None

            if not domain:
                logger.info(f'Domain :: {domain} not found')
                continue

            if not starting_url:
                logger.info(f"URL :: {starting_url} not found")
                continue

            if not brand:
                logger.info(f"Company :: {brand} not found")
                continue

            brand, _ = Brand.objects.get_or_create(name=brand)
            logger.info(f'Company :: {brand} created: {_}')

            domain, _ = Domain.objects.get_or_create(url=domain, brand=brand)
            logger.info(f'Domain :: {domain} created: {_}')
            campaign, created = Campaign.objects.get_or_create(
                name=starting_url,
                domain=domain,
                brand=brand,
                starting_url=starting_url,
            )
            logger.info(f'Campaign :: {campaign} created: {created}')
            if created:
                web_funnel = Funnel(
                    version=1,
                    campaign=campaign,
                    url=starting_url
                )
            else:
                version = campaign.funnels.count() + 1
                web_funnel = Funnel(
                    version=version,
                    campaign=campaign,
                    url=starting_url
                )
            logger.info(f'Funnel :: {web_funnel}')
            web_funnel.is_done = web_funnel_is_done
            web_funnel.save()
            if urls:
                funnel_zip = zipfile.ZipFile(f'/tmp/{web_funnel.id}.zip', 'w')
                funnel_zip.write(os.path.join(funnel_zip_path, folder, 'result.json'))
                for e, funnel in enumerate(sorted(os.listdir(os.path.join(funnel_zip_path, folder)))):
                    logger.info(f'Number of url :: {e} funnel :: {funnel}')
                    if "json" in funnel:
                        continue
                    url = urls[e]
                    step = e + 1

                    with open(os.path.join(funnel_zip_path, folder, funnel), 'rb') as imj:
                        page = Page(
                            url=url,
                            funnel=web_funnel,
                            step=step,
                            screenshot=File(imj)
                        )
                        funnel_zip.write(os.path.join(funnel_zip_path, folder, funnel))
                        page.save()
                        logger.info(f'funnel :: {funnel}')
                web_funnel.archive = File(funnel_zip)
                web_funnel.save()
                funnel_zip.close()
                if final_result:
                    for item in final_result:
                        subscription = Subscription(
                            funnel=web_funnel,
                            title=item.get('subscription_name'),
                            duration=item.get('subscription_duration'),
                            price=item.get('introductory_price'),

                        )
                        subscription.save()

            else:
               continue

#
# f = Path('success/6b6a19ed-58d6-49a0-93b3-d82139b580b9.zip')
# upload_funnel(f)