"""REST client with one method per server endpoint.

The first line of every method docstring names its endpoint. Requests go over
HTTPS to the address from the login window, and every call except ``login``
sends the JWT in the ``Authorization: Bearer`` header. Documents and signatures
travel as base64, shares in the JSON format of ``serialize_share``.
"""

from client.app.crypto.sss import Share
from client.app.models import (
    GroupDetail,
    GroupSummary,
    SignRequestDetail,
    SignRequestRole,
    SignRequestSummary,
    User,
)


class ApiError(Exception):
    """Failed request; ``status_code`` is None when the server could not be reached."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ApiClient:
    def __init__(self, server_address: str, access_token: str | None = None) -> None:
        self.base_url = f"https://{server_address}"
        self.access_token = access_token

    def login(self, username: str, password: str) -> str:
        """POST /auth/login

        Return the JWT and keep it for the following requests.
        """
        raise NotImplementedError

    def me(self) -> User:
        """GET /me"""
        raise NotImplementedError

    def list_users(self) -> list[User]:
        """GET /users

        All accounts, including their online state, for inviting to a group.
        """
        raise NotImplementedError

    def create_group(self, name: str, threshold: int, invitee_ids: list[int]) -> GroupDetail:
        """POST /groups"""
        raise NotImplementedError

    def list_groups(self) -> list[GroupSummary]:
        """GET /groups"""
        raise NotImplementedError

    def get_group(self, group_id: int) -> GroupDetail:
        """GET /groups/{group_id}"""
        raise NotImplementedError

    def accept_invitation(self, group_id: int) -> None:
        """POST /groups/{group_id}/accept"""
        raise NotImplementedError

    def decline_invitation(self, group_id: int) -> None:
        """POST /groups/{group_id}/decline"""
        raise NotImplementedError

    def generate_key(self, group_id: int) -> None:
        """POST /groups/{group_id}/generate

        Only starts key creation; members learn about their shares from ``share_ready``.
        """
        raise NotImplementedError

    def get_my_share(self, group_id: int) -> Share:
        """GET /groups/{group_id}/my-share"""
        raise NotImplementedError

    def acknowledge_share(self, group_id: int) -> None:
        """POST /groups/{group_id}/shares/ack

        Call only after the encrypted share file has been saved.
        """
        raise NotImplementedError

    def create_sign_request(
        self, group_id: int, doc_name: str, document: bytes, share: Share
    ) -> SignRequestDetail:
        """POST /sign-requests

        The SHA-256 of ``document`` is computed here and sent with it.
        """
        raise NotImplementedError

    def list_sign_requests(self, role: SignRequestRole) -> list[SignRequestSummary]:
        """GET /sign-requests"""
        raise NotImplementedError

    def get_sign_request(self, request_id: int) -> SignRequestDetail:
        """GET /sign-requests/{request_id}"""
        raise NotImplementedError

    def approve(self, request_id: int, share: Share) -> None:
        """POST /sign-requests/{request_id}/approve"""
        raise NotImplementedError

    def reject(self, request_id: int, reason: str | None = None) -> None:
        """POST /sign-requests/{request_id}/reject"""
        raise NotImplementedError

    def cancel(self, request_id: int) -> None:
        """POST /sign-requests/{request_id}/cancel"""
        raise NotImplementedError

    def get_signature(self, request_id: int) -> bytes:
        """GET /sign-requests/{request_id}/signature

        Return the DER signature bytes.
        """
        raise NotImplementedError
