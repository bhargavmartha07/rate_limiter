import hashlib

import bcrypt

from repositories.client_repository import ClientRepository, DuplicateClientError
from config.settings import settings


class ClientService:
    def __init__(self, client_repo: ClientRepository):
        self.client_repo = client_repo

    def register(self, client_id: str, api_key: str, max_requests: int, window_seconds: int) -> dict:
        hashed_key = bcrypt.hashpw(
            api_key.encode("utf-8"),
            bcrypt.gensalt(settings.bcrypt_rounds),
        ).decode("utf-8")

        key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()

        try:
            client = self.client_repo.create(client_id, hashed_key, key_hash, max_requests, window_seconds)
        except DuplicateClientError:
            raise

        return {
            "clientId": client.client_id,
            "maxRequests": client.max_requests,
            "windowSeconds": client.window_seconds,
        }
