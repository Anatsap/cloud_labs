import os
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from azure.storage.blob import BlobSasPermissions, BlobServiceClient, generate_blob_sas


def _settings():
    return (os.environ["STORAGE_ACCOUNT_NAME"], os.environ["STORAGE_ACCOUNT_KEY"],
            os.environ.get("IMAGES_CONTAINER", "images"))


def _signed_url(object_key, permission, minutes):
    account, key, container = _settings()
    token = generate_blob_sas(
        account_name=account,
        container_name=container,
        blob_name=object_key,
        account_key=key,
        permission=permission,
        expiry=datetime.now(timezone.utc) + timedelta(minutes=minutes),
        protocol="https",
    )
    return f"https://{account}.blob.core.windows.net/{container}/{quote(object_key, safe='/')}?{token}"


def upload_url(object_key, minutes=10):
    return _signed_url(object_key, BlobSasPermissions(create=True, write=True), minutes)


def read_url(object_key, minutes=15):
    return _signed_url(object_key, BlobSasPermissions(read=True), minutes)


def blob_size(object_key):
    account, key, container = _settings()
    service = BlobServiceClient(f"https://{account}.blob.core.windows.net", credential=key)
    return service.get_blob_client(container, object_key).get_blob_properties().size