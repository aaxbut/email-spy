from storages.backends.azure_storage import AzureStorage


class PublicAzureStorage(AzureStorage):
    file_overwrite = False