from __future__ import annotations

from typing import Literal

from fastapi import APIRouter

from api.routers.deps import CtxDep, UserDep, VerifiedDep
from api.schemas.requests import (
    DecisionIn,
    HandoverIn,
    HandoverOut,
    MeetingIn,
    MessageIn,
    MessageOut,
    RequestIn,
    RequestOut,
    SafePointOut,
)
from api.schemas.trust import RatingIn, RequestRatingsOut
from api.services import handover, meetings, messages, requests, trust

router = APIRouter()


@router.post("/listings/{listing_id}/requests", response_model=RequestOut, status_code=201, tags=["requests"])
def create(listing_id: int, data: RequestIn, ctx: CtxDep, user: VerifiedDep):
    return requests.create(ctx, user, listing_id, data)


@router.get("/listings/{listing_id}/my-request", response_model=RequestOut | None, tags=["requests"])
def my_request(listing_id: int, ctx: CtxDep, user: UserDep):
    return requests.mine_for_listing(ctx, user, listing_id)


@router.get("/requests", response_model=list[RequestOut], tags=["requests"])
def my_requests(ctx: CtxDep, user: UserDep, direction: Literal["incoming", "outgoing", "all"] = "all",
                scope: Literal["active", "history", "all"] = "all", listing_id: int | None = None):
    """incoming = requests on my listings, outgoing = requests I made."""
    return requests.for_user(ctx, user, direction, scope, listing_id)


@router.get("/requests/{request_id}", response_model=RequestOut, tags=["requests"])
def detail(request_id: int, ctx: CtxDep, user: UserDep):
    return requests.out(ctx, user, request_id)


@router.post("/requests/{request_id}/decision", response_model=RequestOut, tags=["requests"])
def decide(request_id: int, data: DecisionIn, ctx: CtxDep, user: UserDep):
    return requests.decide(ctx, user, request_id, data.decision == "APPROVE")


@router.post("/requests/{request_id}/cancel", response_model=RequestOut, tags=["requests"])
def cancel(request_id: int, ctx: CtxDep, user: UserDep):
    return requests.cancel(ctx, user, request_id)


# --- handover ---

@router.get("/requests/{request_id}/handover", response_model=HandoverOut, tags=["handover"])
def handover_code(request_id: int, ctx: CtxDep, user: UserDep):
    """QR and PIN, visible only to the receiver."""
    return handover.view(ctx, user, request_id)


@router.post("/handover", response_model=RequestOut, tags=["handover"])
def complete(data: HandoverIn, ctx: CtxDep, user: UserDep):
    """The giver sends the scanned QR text, or the PIN together with request_id."""
    return handover.complete(ctx, user, data.code, data.request_id)


# --- meeting ---

@router.get("/safe-points", response_model=list[SafePointOut], tags=["meetings"])
def safe_points(ctx: CtxDep, city: str | None = None):
    return meetings.safe_points(ctx, city)


@router.get("/requests/{request_id}/safe-points", response_model=list[SafePointOut], tags=["meetings"])
def suggestions(request_id: int, ctx: CtxDep, user: UserDep):
    """Nearest safe points to the midpoint between both sides."""
    return meetings.suggest(ctx, user, request_id)


@router.post("/requests/{request_id}/meeting", response_model=RequestOut, tags=["meetings"])
def plan_meeting(request_id: int, data: MeetingIn, ctx: CtxDep, user: UserDep):
    return meetings.plan(ctx, user, request_id, data)


@router.post("/requests/{request_id}/no-show", response_model=RequestOut, tags=["meetings"])
def no_show(request_id: int, ctx: CtxDep, user: UserDep):
    return meetings.report_no_show(ctx, user, request_id)


# --- messages ---

@router.get("/requests/{request_id}/messages", response_model=list[MessageOut], tags=["messages"])
def conversation(request_id: int, ctx: CtxDep, user: UserDep):
    """Reading the conversation marks the other side's messages as read."""
    return messages.conversation(ctx, user, request_id)


@router.post("/requests/{request_id}/messages", response_model=MessageOut, status_code=201, tags=["messages"])
def send_message(request_id: int, data: MessageIn, ctx: CtxDep, user: UserDep):
    return messages.send(ctx, user, request_id, data.body)


# --- ratings ---

@router.get("/requests/{request_id}/ratings", response_model=RequestRatingsOut, tags=["trust"])
def ratings(request_id: int, ctx: CtxDep, user: UserDep):
    return trust.request_ratings(ctx, user, request_id)


@router.post("/requests/{request_id}/ratings", response_model=RequestRatingsOut, status_code=201, tags=["trust"])
def rate(request_id: int, data: RatingIn, ctx: CtxDep, user: UserDep):
    return trust.rate(ctx, user, request_id, data)
