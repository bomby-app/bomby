import asyncio
import json

from harnesses import CLAUDE_CODE, GOOSE
from task_board import ATTRIBUTE, KEEP, TASK_CHARS, TASKS_BYTES, TaskBoard


def board() -> tuple[TaskBoard, list[list[dict[str, object]]]]:
    sent: list[list[dict[str, object]]] = []

    async def publish(attributes: dict[str, str]) -> None:
        sent.append(json.loads(attributes[ATTRIBUTE]))

    return TaskBoard(publish), sent


def test_a_task_is_published_when_it_starts_and_when_it_ends() -> None:
    b, sent = board()

    async def scenario() -> None:
        id = b.add(CLAUDE_CODE, "landing-page", "fix the header")
        await b.publish()
        await b.finish(id, "done")

    asyncio.run(scenario())

    assert [t["status"] for t in sent[0]] == ["working"]
    (task,) = sent[1]
    assert task["agent"] == "claude" and task["agentName"] == "Claude"
    assert task["session"] == "landing-page" and task["task"] == "fix the header"
    assert task["status"] == "done" and task["endedAt"] is not None


def test_only_the_latest_tasks_are_kept_and_long_ones_are_shortened() -> None:
    b, sent = board()

    async def scenario() -> None:
        for n in range(KEEP + 5):
            id = b.add(GOOSE, f"s{n}", "x" * (TASK_CHARS + 50))
            await b.finish(id, "done")
            await b.publish()

    asyncio.run(scenario())

    latest = sent[-1]
    assert len(latest) == KEEP and latest[0]["session"] == "s5"
    assert len(str(latest[0]["task"])) == TASK_CHARS


def test_a_running_task_is_kept_past_the_latest_twenty() -> None:
    b, _ = board()

    async def scenario() -> str:
        running = b.add(CLAUDE_CODE, "long", "the long one")
        for n in range(KEEP):
            id = b.add(GOOSE, f"s{n}", "quick")
            await b.finish(id, "done")
        return running

    running = asyncio.run(scenario())
    assert running in [t.id for t in b.tasks]
    assert len(b.tasks) == KEEP
    assert b.request(running) == "the long one"


def test_the_list_goes_back_to_twenty_once_running_tasks_finish() -> None:
    b, sent = board()

    async def scenario() -> list[str]:
        ids = [b.add(GOOSE, f"s{n}", f"task {n}") for n in range(KEEP + 1)]
        for id in ids:
            await b.finish(id, "done")
        return ids

    ids = asyncio.run(scenario())
    assert [t.id for t in b.tasks] == ids[1:]
    assert b.request(ids[0]) is None
    # The page saw the trimmed one end before its row went, so it can notify.
    assert {"id": ids[0], "status": "done"}.items() <= sent[0][0].items()
    assert ids[0] not in [t["id"] for t in sent[1]]


def published_payloads() -> tuple[TaskBoard, list[str]]:
    published: list[str] = []

    async def publish(attributes: dict[str, str]) -> None:
        published.append(attributes[ATTRIBUTE])

    return TaskBoard(publish), published


def test_past_its_bytes_the_list_leaves_out_finished_rows_first() -> None:
    b, published = published_payloads()
    # The voice model names sessions, so a row can be long: 20 of these pass the budget.
    long = "x" * 3000

    async def scenario() -> tuple[list[str], list[str]]:
        running = [b.add(GOOSE, long, "first")]
        finished = [b.add(GOOSE, long, f"f{n}") for n in range(5)]
        running += [b.add(GOOSE, long, f"r{n}") for n in range(KEEP - 6)]
        for id in finished:
            await b.finish(id, "done")
        return running, finished

    running, finished = asyncio.run(scenario())
    payload = published[-1]
    ids = [t["id"] for t in json.loads(payload)]
    assert len(payload.encode()) <= TASKS_BYTES
    assert set(running) <= set(ids), "every running task keeps its row"
    left_out = [id for id in finished if id not in ids]
    assert left_out and left_out == finished[: len(left_out)], "oldest finished first"


def test_past_its_bytes_with_every_task_running_the_newest_are_shown() -> None:
    b, published = published_payloads()

    async def scenario() -> list[str]:
        ids = [b.add(GOOSE, f"s{n}", "é" * TASK_CHARS) for n in range(300)]
        await b.publish()
        return ids

    running = asyncio.run(scenario())
    payload = published[-1]
    ids = [t["id"] for t in json.loads(payload)]
    assert len(payload.encode()) <= TASKS_BYTES
    assert ids == running[-len(ids) :]
    assert len(b.tasks) == 300, "they stay on the board"


def test_stopping_a_joined_request_marks_the_long_running_task() -> None:
    b, _ = board()

    async def scenario() -> tuple[str, str]:
        running = b.add(CLAUDE_CODE, "page", "hang")
        joined = b.add(CLAUDE_CODE, "page", "make it blue")
        b.track(running, lambda: False, lambda: True)
        b.track(joined, lambda: False, lambda: True)
        for n in range(KEEP):
            id = b.add(GOOSE, f"s{n}", "quick")
            await b.finish(id, "done")
        return running, joined

    running, joined = asyncio.run(scenario())
    assert b.stop(joined) == "stopped"
    assert b.stopped_by_user(running)
    assert b.stopped_by_user(joined)


def test_a_failed_publish_never_stops_the_work() -> None:
    async def publish(attributes: dict[str, str]) -> None:
        raise RuntimeError(f"not connected, {len(attributes)} attribute lost")

    b = TaskBoard(publish)

    async def scenario() -> str:
        id = b.add(CLAUDE_CODE, "main", "hello")
        await b.publish()
        await b.finish(id, "failed")
        return id

    assert asyncio.run(scenario()) == "1"
    assert b.tasks[0].status == "failed"


def test_a_repeat_is_the_same_request_word_for_word() -> None:
    b, _ = board()
    head = "x" * TASK_CHARS
    _ = b.add(CLAUDE_CODE, "page", head + " then make it blue")
    # Shortened alike on the board, but a different request.
    assert b.repeat_of(CLAUDE_CODE, "page", head + " then make it red") is None
    assert b.repeat_of(CLAUDE_CODE, "page", head + " then make it blue") is not None
    assert b.repeat_of(GOOSE, "page", head + " then make it blue") is None
    assert b.repeat_of(CLAUDE_CODE, "other", head + " then make it blue") is None


def test_a_finished_request_is_no_longer_a_repeat() -> None:
    b, _ = board()

    async def scenario() -> None:
        steered = b.add(CLAUDE_CODE, "page", "fix the header")
        # A steered request is marked added once the task it joined has ended.
        await b.finish(steered, "added")

    asyncio.run(scenario())
    assert b.repeat_of(CLAUDE_CODE, "page", "fix the header") is None
