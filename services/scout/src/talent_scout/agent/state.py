from typing import Annotated, TypedDict

from talent_scout.schemas import Brief, Plan, Request


def merge_batches(previous: dict, incoming: dict):
    return {**previous, **incoming}


class ScoutState(TypedDict, total=False):
    request: Request
    questions: list[str]
    history: list[dict[str, str]]
    plan: Plan
    attempt: int
    posting_ids: list[str]
    batches: Annotated[dict[str, dict], merge_batches]
    notes: list[str]
    brief: Brief


class BatchState(TypedDict):
    batch_id: str
    ids: list[str]
    request: Request
