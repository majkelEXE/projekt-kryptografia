"""Sample data shown in the tabs until they load it from the server."""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from client.app.models import (
    GroupDetail,
    GroupMember,
    GroupStatus,
    InvitationStatus,
    LocalShare,
    ShareStatus,
    SignRequestDetail,
    SignRequestStatus,
    User,
)
from client.app.core.session import Session

_OTHER_USERNAMES = ("maciej", "piotr", "mateusz", "michal")


@dataclass(frozen=True)
class DemoData:
    users: tuple[User, ...]
    groups: tuple[GroupDetail, ...]
    shares: tuple[LocalShare, ...]
    incoming_requests: tuple[SignRequestDetail, ...]
    my_requests: tuple[SignRequestDetail, ...]


def _key_id(group_name: str) -> str:
    return sha256(group_name.encode()).hexdigest()


def build_demo_data(session: Session) -> DemoData:
    """Build a consistent set of groups, shares and requests around the logged-in user."""
    me = User(session.user_id, session.username, online=True)
    others = [name for name in _OTHER_USERNAMES if name != session.username][:3]
    a, b, c = (User(index, name, online=index != 3) for index, name in enumerate(others, start=1))
    users = (me, a, b, c)

    accepted, invited = InvitationStatus.ACCEPTED, InvitationStatus.PENDING
    saved, awaiting = ShareStatus.SAVED, ShareStatus.AWAITING

    def member(user: User, invitation: InvitationStatus, share: ShareStatus) -> GroupMember:
        return GroupMember(user.id, user.username, invitation, share)

    def make_group(
        group_id: int,
        name: str,
        threshold: int,
        status: GroupStatus,
        founder: User,
        members: tuple[GroupMember, ...],
        day: int,
    ) -> GroupDetail:
        mine = next(m for m in members if m.user_id == me.id)
        has_key = status in (GroupStatus.GENERATING, GroupStatus.ACTIVE)
        return GroupDetail(
            id=group_id,
            name=name,
            threshold=threshold,
            member_count=len(members),
            status=status,
            created_by=founder.id,
            created_by_username=founder.username,
            my_invitation_status=mine.invitation_status,
            my_share_status=mine.share_status,
            created_at=datetime(2026, 11, day, 10, 0),
            public_key_pem=None,
            key_id=_key_id(name) if has_key else None,
            members=members,
        )

    board = make_group(
        1, "Zarząd", 2, GroupStatus.ACTIVE, a,
        (member(a, accepted, saved), member(me, accepted, saved), member(b, accepted, saved)),
        day=1,
    )
    project = make_group(
        2, "Projekt kryptografia", 3, GroupStatus.ACTIVE, me,
        tuple(member(user, accepted, saved) for user in users),
        day=1,
    )
    accounting = make_group(
        3, "Księgowość", 2, GroupStatus.PROPOSED, b,
        (member(b, accepted, awaiting), member(me, invited, awaiting), member(c, invited, awaiting)),
        day=3,
    )
    it = make_group(
        4, "Dział IT", 2, GroupStatus.READY, me,
        (member(me, accepted, awaiting), member(a, accepted, awaiting), member(c, accepted, awaiting)),
        day=3,
    )
    audit = make_group(
        5, "Audyt", 2, GroupStatus.GENERATING, a,
        (member(a, accepted, saved), member(me, accepted, awaiting), member(b, accepted, awaiting)),
        day=4,
    )
    hr = make_group(
        6, "Kadry", 2, GroupStatus.FAILED, me,
        (member(me, accepted, awaiting), member(b, accepted, awaiting)),
        day=4,
    )

    share_dir = Path.home() / "udzialy"
    shares = (
        LocalShare("Komputer domowy", board.key_id, share_dir / "zarzad.share.json"),
        LocalShare("Laptop", project.key_id, share_dir / "projekt.share.json"),
    )

    def make_request(
        request_id: int,
        group: GroupDetail,
        initiator: User,
        doc_name: str,
        text: str,
        status: SignRequestStatus,
        approvals: int,
        rejections: int = 0,
        tampered: bool = False,
    ) -> SignRequestDetail:
        content = text.encode()
        digest = sha256(content + b"!" if tampered else content).hexdigest()
        return SignRequestDetail(
            id=request_id,
            group_id=group.id,
            group_name=group.name,
            initiator_id=initiator.id,
            initiator_username=initiator.username,
            doc_name=doc_name,
            doc_sha256=digest,
            status=status,
            threshold=group.threshold,
            approvals=approvals,
            rejections=rejections,
            created_at=datetime(2026, 11, 4, 8 + request_id, 15),
            doc_content=content,
            responses=(),
        )

    pending, completed = SignRequestStatus.PENDING, SignRequestStatus.COMPLETED
    incoming = (
        make_request(1, board, a, "umowa_najmu.txt",
                "Umowa najmu lokalu nr 12.\nCzynsz: 2500 zł miesięcznie.\n", pending, 1),
        make_request(2, project, b, "faktura_2026_11.txt",
                "Faktura 11/2026\nKwota: 1230,00 zł\n", pending, 1, tampered=True),
        make_request(5, project, c, "oferta.txt", "Oferta współpracy na rok 2027.\n", completed, 3),
        make_request(6, board, a, "aneks.txt", "Aneks nr 1 do umowy.\n", SignRequestStatus.CANCELLED, 1),
        make_request(7, project, b, "zamowienie.txt", "Zamówienie sprzętu.\n",
                SignRequestStatus.FAILED, 1, rejections=2),
    )
    mine = (
        make_request(3, project, me, "regulamin.txt", "Regulamin pracowni.\n", pending, 2),
        make_request(4, board, me, "protokol.txt", "Protokół z zebrania zarządu.\n", completed, 2),
    )

    return DemoData(users, (board, project, accounting, it, audit, hr), shares, incoming, mine)
