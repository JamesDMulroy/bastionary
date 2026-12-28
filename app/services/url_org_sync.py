# url_org_sync.py

import os
import shutil


def sync_urls(source_dir, target_dir):
    """
    Synchronizes URLs from source directory to target directory.
    """
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)

    for item in os.listdir(source_dir):
        source_item = os.path.join(source_dir, item)
        target_item = os.path.join(target_dir, item)

        if os.path.isdir(source_item):
            sync_urls(source_item, target_item)
        else:
            shutil.copy2(source_item, target_item)

if __name__ == "__main__":
    source_directory = os.path.join(os.path.dirname(__file__), "..", "source_urls")
    target_directory = os.path.join(os.path.dirname(__file__), "..", "target_urls")
    sync_urls(source_directory, target_directory)
