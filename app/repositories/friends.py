from app import db
from app.models import FriendRequest, User
from sqlalchemy import and_, or_
from app.models import FriendRequest

class FriendRepository:

    @staticmethod
    def get_request_between_users(user_a_id, user_b_id):
        """
        Is there already a request between these two users (whoever sent it)?
        -> checks both a request from A->B and B->A
        """
        a_sent_to_b = and_(
            FriendRequest.from_user_id == user_a_id,
            FriendRequest.to_user_id == user_b_id,
        )

        b_sent_to_a = and_(
            FriendRequest.from_user_id == user_b_id,
            FriendRequest.to_user_id == user_a_id,
        )
        
        return FriendRequest.query.filter(or_(a_sent_to_b, b_sent_to_a)).first()
    #why static: @staticmethods have no self -> the repository has no data of its own to keep in `self` (stateless) since all the data is in the database (reached through db.session)


    @staticmethod
    def get_friend_ids(user_id):
        """
        Return the ids of this user's friends (accepted)
        """
        involves_user = or_(
            FriendRequest.from_user_id == user_id,
            FriendRequest.to_user_id == user_id,
        )
        accepted_requests = FriendRequest.query.filter(
            FriendRequest.status == "accepted",
            involves_user,
        ).all()

        friend_ids = []
        for request in accepted_requests:
            if request.from_user_id == user_id:
                friend_ids.append(request.to_user_id)
            else:
                friend_ids.append(request.from_user_id)
        return friend_ids
    
    @staticmethod
    def get_request(request_id) -> FriendRequest | None:
        """
        Returns a request with the given request_id, or None if it doesn't exist
        """
        return FriendRequest.query.filter_by(id=request_id).first()

    @staticmethod
    def add(request: FriendRequest) -> None:
        """
        Stages a new request to be saved in the DB (it will then committed in DB in the service)
        """
        db.session.add(request)
    
    @staticmethod
    def delete(request: FriendRequest) -> None:
        """
        Stages a request to be deleted from the DB (for example when someone rejects your invitation); (it will then committed in DB in the service)
        """
        db.session.delete(request)

    @staticmethod
    def incoming_pending(user_id: int) -> list[FriendRequest]:
        """Pending requests sent TO this user, oldest first (the ones they can accept or decline)."""
        # The (to_user_id, status) index in models.py was made for this query.
        return (
            FriendRequest.query.filter_by(to_user_id=user_id, status="pending")
            .order_by(FriendRequest.created_at)
            .all()
        )

    @staticmethod
    def outgoing_pending(user_id: int) -> list[FriendRequest]:
        """Pending requests sent BY this user, oldest first (the ones they can cancel)."""
        return (
            FriendRequest.query.filter_by(from_user_id=user_id, status="pending")
            .order_by(FriendRequest.created_at)
            .all()
        )

    @staticmethod
    def friends_of(user_id: int) -> list[User]:
        """
        To obtain a list of this user's friends (as User objects), sorted by username (A→Z).
        """
        friend_ids = FriendRepository.get_friend_ids(user_id)
        # .in_(ids) is SQL "WHERE id IN (7, 4, …)". An empty list gives [].
        return User.query.filter(User.id.in_(friend_ids)).order_by(User.username).all()
