from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections

from billing.models import Document, Series
from billing.serializers import DraftSerializer
from billing.services import create_draft, issue_simulation, validate_draft
from outbox.models import Event

pytestmark = pytest.mark.django_db(transaction=True)


def parallel(function, count=2):
    barrier = Barrier(count)

    def runner(index):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return function(index)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=count) as pool:
        futures = [pool.submit(runner, i) for i in range(count)]
        return [future.result(timeout=20) for future in futures]


def normalized(payload):
    serializer = DraftSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def test_simultaneous_create_same_actor_same_key_has_one_document(actor, payload):
    def work(index):
        user = get_user_model().objects.get(pk=actor.pk)
        doc, created = create_draft(user, normalized(deepcopy(payload)), "same")
        return str(doc.pk), created

    result = parallel(work)
    assert result[0][0] == result[1][0]
    assert sorted(x[1] for x in result) == [False, True]
    assert Document.objects.count() == 1


def test_simultaneous_different_actors_cannot_duplicate_origin(actor, outsider, payload):
    from common.exceptions import Conflict

    ids = [actor.pk, outsider.pk]

    def work(index):
        user = get_user_model().objects.get(pk=ids[index])
        try:
            create_draft(user, normalized(deepcopy(payload)), f"key-{index}")
            return "created"
        except Conflict:
            return "conflict"

    assert sorted(parallel(work)) == ["conflict", "created"]
    assert Document.objects.count() == 1


def test_simultaneous_issue_assigns_unique_numbers(actor, outsider, payload, monkeypatch):
    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: True)
    users = [actor, outsider]
    docs = []
    for index, user in enumerate(users):
        data = deepcopy(payload)
        data["origin_reference"] = f"ORDER-{index}"
        doc, _ = create_draft(user, normalized(data), f"draft-{index}")
        doc = validate_draft(user, doc.pk, 1)
        docs.append(doc.pk)

    def work(index):
        user = get_user_model().objects.get(pk=users[index].pk)
        doc = issue_simulation(user, docs[index], 2, f"issue-{index}")
        return doc.sequence

    assert sorted(parallel(work)) == [1, 2]
    assert Event.objects.count() == 2
    assert Series.objects.get().next_number == 3


def test_simultaneous_issue_same_document_only_one_event(actor, payload, monkeypatch):
    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: True)
    doc, _ = create_draft(actor, normalized(payload), "draft")
    doc = validate_draft(actor, doc.pk, 1)

    def work(index):
        user = get_user_model().objects.get(pk=actor.pk)
        return issue_simulation(user, doc.pk, 2, f"issue-{index}").sequence

    assert parallel(work) == [1, 1]
    assert Event.objects.count() == 1
    assert Series.objects.get().next_number == 2
