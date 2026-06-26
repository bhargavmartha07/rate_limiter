from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models.client import Client


class DuplicateClientError(Exception):
    pass


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, client_id: str, api_key: str, api_key_hash: str, max_requests: int, window_seconds: int) -> Client:
        client = Client(
            client_id=client_id,
            api_key=api_key,
            api_key_hash=api_key_hash,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
        self.db.add(client)
        try:
            self.db.commit()
            self.db.refresh(client)
            return client
        except IntegrityError:
            self.db.rollback()
            raise DuplicateClientError("Client ID or API Key already exists")

    def get_by_client_id(self, client_id: str) -> Client | None:
        return self.db.query(Client).filter(Client.client_id == client_id).first()

    def count(self) -> int:
        return self.db.query(Client).count()
