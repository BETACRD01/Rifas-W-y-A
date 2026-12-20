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


def test_simultaneous_create_same_actor_same_key_has_one_document(actor, payload, platform):
    def work(index):
        user = get_user_model().objects.get(pk=actor.pk)
        doc, created = create_draft(
            user, normalized(deepcopy(payload)), "same", platform_id=platform.pk
        )
        return str(doc.pk), created

    result = parallel(work)
    assert result[0][0] == result[1][0]
    assert sorted(x[1] for x in result) == [False, True]
    assert Document.objects.count() == 1


def test_simultaneous_different_actors_cannot_duplicate_origin(actor, coworker, payload, platform):
    from common.exceptions import Conflict

    ids = [actor.pk, coworker.pk]

    def work(index):
        user = get_user_model().objects.get(pk=ids[index])
        try:
            create_draft(
                user, normalized(deepcopy(payload)), f"key-{index}", platform_id=platform.pk
            )
            return "created"
        except Conflict:
            return "conflict"

    assert sorted(parallel(work)) == ["conflict", "created"]
    assert Document.objects.count() == 1


def test_simultaneous_issue_assigns_unique_numbers(actor, coworker, payload, platform, monkeypatch):
    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: True)
    users = [actor, coworker]
    docs = []
    for index, user in enumerate(users):
        data = deepcopy(payload)
        data["origin_reference"] = f"ORDER-{index}"
        doc, _ = create_draft(user, normalized(data), f"draft-{index}", platform_id=platform.pk)
        doc = validate_draft(user, doc.pk, 1, platform_id=platform.pk)
        docs.append(doc.pk)

    def work(index):
        user = get_user_model().objects.get(pk=users[index].pk)
        doc = issue_simulation(user, docs[index], 2, f"issue-{index}", platform_id=platform.pk)
        return doc.sequence

    assert sorted(parallel(work)) == [1, 2]
    assert Event.objects.count() == 2
    assert Series.objects.get().next_number == 3


def test_simultaneous_issue_same_document_only_one_event(actor, payload, platform, monkeypatch):
    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: True)
    doc, _ = create_draft(actor, normalized(payload), "draft", platform_id=platform.pk)
    doc = validate_draft(actor, doc.pk, 1, platform_id=platform.pk)

    def work(index):
        user = get_user_model().objects.get(pk=actor.pk)
        return issue_simulation(user, doc.pk, 2, f"issue-{index}", platform_id=platform.pk).sequence

    assert parallel(work) == [1, 1]
    assert Event.objects.count() == 1
    assert Series.objects.get().next_number == 2


def test_same_platform_same_key_from_different_accounts_is_idempotent(
    actor, coworker, payload, platform
):
    users = [actor, coworker]

    def work(index):
        user = get_user_model().objects.get(pk=users[index].pk)
        doc, created = create_draft(
            user, normalized(deepcopy(payload)), "rotated-credential", platform_id=platform.pk
        )
        return str(doc.pk), created

    result = parallel(work)
    assert result[0][0] == result[1][0]
    assert sorted(x[1] for x in result) == [False, True]
    assert Document.objects.count() == 1


def test_two_platforms_sharing_issuer_use_one_concurrent_sequence(
    actor, coworker, payload, platform, monkeypatch
):
    from platforms.models import Membership, Platform, PlatformIssuer

    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: True)
    other = Platform.objects.create(code="shared-ruc", name="Segunda plataforma")
    PlatformIssuer.objects.create(platform=other, issuer=Series.objects.get().issuer)
    Membership.objects.create(
        user=coworker,
        platform=other,
        can_read=True,
        can_create=True,
        can_edit=True,
        can_validate=True,
        can_issue=True,
    )
    users = [actor, coworker]
    platforms = [platform, other]
    documents = []
    for user, scope in zip(users, platforms):
        doc, _ = create_draft(
            user, normalized(deepcopy(payload)), "same-external-key", platform_id=scope.pk
        )
        doc = validate_draft(user, doc.pk, 1, platform_id=scope.pk)
        documents.append(doc.pk)

    def work(index):
        user = get_user_model().objects.get(pk=users[index].pk)
        return issue_simulation(
            user, documents[index], 2, "same-issue-key", platform_id=platforms[index].pk
        ).sequence

    assert sorted(parallel(work)) == [1, 2]
    assert Series.objects.get().next_number == 3
    assert Document.objects.values("platform_id").distinct().count() == 2
