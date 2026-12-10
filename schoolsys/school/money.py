from django.db import transaction
from django.db.models import Sum

from .models import Entry, Learner, Payment


def balance(learner, account):
    return learner.entries.filter(account=account).aggregate(t=Sum("amount"))["t"] or 0


@transaction.atomic
def move(learner, source, target, amount, user):
    """Move money between pocket and savings without overdrawing."""
    Learner.objects.select_for_update().get(pk=learner.pk)
    if amount <= 0 or balance(learner, source) < amount:
        raise ValueError("Not enough money")
    note = f"{source} to {target}"
    Entry.objects.create(learner=learner, account=source, amount=-amount, note=note, created_by=user)
    Entry.objects.create(learner=learner, account=target, amount=amount, note=note, created_by=user)


@transaction.atomic
def complete(payment_id, receipt="", user=None):
    """Credit a payment exactly once, even if called twice."""
    payment = Payment.objects.select_for_update().get(pk=payment_id)
    if payment.status != Payment.Status.PENDING:
        return False
    payment.status, payment.receipt = Payment.Status.COMPLETED, receipt
    payment.save()
    Entry.objects.create(learner=payment.learner, account=payment.purpose, amount=payment.amount,
                         note=f"{payment.method} {receipt}".strip(), created_by=user)
    return True
