from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils.crypto import constant_time_compare
from rest_framework import serializers
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from . import money, mpesa
from .models import Assignment, Classroom, ExamResult, Learner, Payment, Submission, User


class Login(ObtainAuthToken):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        identifier = request.data.get("username", "").strip()
        if "@" in identifier:
            matches = User.objects.filter(email__iexact=identifier, is_active=True)
            if matches.count() == 1:
                data = request.data.copy()
                data["username"] = matches.first().get_username()
                request._full_data = data
            elif matches.count() > 1:
                return Response({"detail": "This email is linked to more than one account. Sign in with your username."}, status=400)
        return super().post(request, *args, **kwargs)


def learners_for(user):
    """The one place that decides who can see which child."""
    if user.role == "admin":
        return Learner.objects.all()
    if user.role == "teacher":
        return Learner.objects.filter(classroom__teacher=user)
    if user.role == "parent":
        return user.children.all()
    return Learner.objects.filter(user=user)


def require(user, *roles):
    if user.role not in roles:
        raise PermissionDenied()


def valid(serializer_class, data):
    s = serializer_class(data=data)
    s.is_valid(raise_exception=True)
    return s.validated_data


class AssignmentIn(serializers.Serializer):
    classroom = serializers.IntegerField()
    title = serializers.CharField(max_length=120)
    instructions = serializers.CharField()
    due_date = serializers.DateField()


class SubmissionIn(serializers.Serializer):
    answer = serializers.CharField()


class FeedbackIn(serializers.Serializer):
    feedback = serializers.CharField()


class ResultIn(serializers.Serializer):
    exam = serializers.CharField(max_length=60)
    subject = serializers.CharField(max_length=40)
    score = serializers.IntegerField(min_value=0, max_value=100)


class AmountIn(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=1)


class PaymentIn(AmountIn):
    purpose = serializers.ChoiceField(["fees", "pocket"])
    method = serializers.ChoiceField(["mpesa", "bank"])
    bank_reference = serializers.CharField(required=False, max_length=60)


@api_view(["GET"])
def me(request):
    u = request.user
    rooms = Classroom.objects.filter(teacher=u) if u.role == "teacher" else Classroom.objects.all() if u.role == "admin" else Classroom.objects.none()
    room_data = list(rooms.values("id", "name"))
    learners = learners_for(u).select_related("user", "classroom")
    data = {"name": u.get_full_name() or u.username, "role": u.role, "classrooms": room_data, "learners": [
        {"id": l.id, "name": l.user.get_full_name(), "classroom": l.classroom.name}
        for l in learners]}
    if u.role == "admin":
        data["parents"] = [{
            "name": parent.get_full_name() or parent.username,
            "email": parent.email,
            "phone": parent.phone,
            "learners": [child.user.get_full_name() or child.user.username for child in parent.children.select_related("user")],
        } for parent in User.objects.filter(role="parent").prefetch_related("children__user")]
        data["teachers"] = [{
            "name": teacher.get_full_name() or teacher.username,
            "email": teacher.email,
            "classrooms": list(teacher.classroom_set.values_list("name", flat=True)),
        } for teacher in User.objects.filter(role="teacher").prefetch_related("classroom_set")]
    return Response(data)


@api_view(["GET", "POST"])
def assignments(request):
    u = request.user
    if request.method == "POST":
        require(u, "teacher")
        d = valid(AssignmentIn, request.data)
        room = get_object_or_404(Classroom, pk=d.pop("classroom"), teacher=u)
        return Response({"id": Assignment.objects.create(classroom=room, **d).id}, status=201)
    children = list(learners_for(u).select_related("user"))
    rooms = [c.classroom_id for c in children]
    if u.role == "teacher":
        rooms = Classroom.objects.filter(teacher=u)
    out = []
    for a in Assignment.objects.filter(classroom__in=rooms).select_related("classroom").order_by("due_date"):
        item = {"id": a.id, "title": a.title, "instructions": a.instructions,
                "due_date": a.due_date, "classroom": a.classroom.name}
        if u.role == "teacher":
            item["submitted"] = a.submission_set.count()
        else:
            work = {w.learner_id: w for w in a.submission_set.filter(learner__in=children)}
            item["work"] = [{
                "learner": c.user.get_full_name(),
                "answer": work[c.id].answer if c.id in work else None,
                "feedback": work[c.id].feedback if c.id in work else "",
            } for c in children if c.classroom_id == a.classroom_id]
        out.append(item)
    return Response(out)


@api_view(["POST"])
def submit(request, pk):
    require(request.user, "learner")
    learner = request.user.learner
    assignment = get_object_or_404(Assignment, pk=pk, classroom=learner.classroom)
    if Submission.objects.filter(assignment=assignment, learner=learner).exclude(feedback="").exists():
        raise ValidationError("Your teacher has already marked this")
    Submission.objects.update_or_create(assignment=assignment, learner=learner,
                                        defaults=valid(SubmissionIn, request.data))
    return Response(status=204)


@api_view(["GET"])
def submissions(request, pk):
    require(request.user, "teacher")
    assignment = get_object_or_404(Assignment, pk=pk, classroom__teacher=request.user)
    return Response([{"id": w.id, "learner": w.learner.user.get_full_name(),
                      "answer": w.answer, "feedback": w.feedback}
                     for w in assignment.submission_set.select_related("learner__user")])


@api_view(["POST"])
def feedback(request, pk):
    require(request.user, "teacher")
    work = get_object_or_404(Submission, pk=pk, assignment__classroom__teacher=request.user)
    work.feedback = valid(FeedbackIn, request.data)["feedback"]
    work.save(update_fields=["feedback"])
    return Response(status=204)


@api_view(["POST"])
def logout(request):
    request.auth.delete()
    return Response(status=204)


@api_view(["GET", "POST"])
def results(request, learner_id):
    learner = get_object_or_404(learners_for(request.user), pk=learner_id)
    if request.method == "POST":
        require(request.user, "teacher")
        d = valid(ResultIn, request.data)
        ExamResult.objects.update_or_create(learner=learner, exam=d["exam"], subject=d["subject"],
                                            defaults={"score": d["score"]})
        return Response(status=204)
    return Response(list(ExamResult.objects.filter(learner=learner).values("exam", "subject", "score")))


@api_view(["GET"])
def wallet(request, learner_id):
    require(request.user, "admin", "parent", "learner")
    learner = get_object_or_404(learners_for(request.user), pk=learner_id)
    return Response({
        **{a: str(money.balance(learner, a)) for a in ("fees", "pocket", "savings")},
        "history": list(learner.entries.order_by("-id").values("account", "amount", "note", "created_at")[:50]),
    })


@api_view(["POST"])
def save_money(request, learner_id):
    require(request.user, "learner", "parent")
    learner = get_object_or_404(learners_for(request.user), pk=learner_id)
    try:
        money.move(learner, "pocket", "savings", valid(AmountIn, request.data)["amount"], request.user)
    except ValueError as e:
        raise ValidationError(str(e))
    return Response(status=204)


@api_view(["POST"])
def unsave_money(request, learner_id):
    require(request.user, "parent")  # a child cannot empty savings alone
    learner = get_object_or_404(learners_for(request.user), pk=learner_id)
    try:
        money.move(learner, "savings", "pocket", valid(AmountIn, request.data)["amount"], request.user)
    except ValueError as e:
        raise ValidationError(str(e))
    return Response(status=204)


@api_view(["POST"])
def pay(request, learner_id):
    require(request.user, "parent")
    learner = get_object_or_404(learners_for(request.user), pk=learner_id)
    d = valid(PaymentIn, request.data)
    if d["method"] == "bank":
        ref = d.get("bank_reference", "").strip().upper()
        if not ref or Payment.objects.filter(bank_reference=ref).exists():
            raise ValidationError("Give a bank reference that has not been used")
        d["bank_reference"] = ref
    else:
        d.pop("bank_reference", None)
        if d["amount"] % 1 or not request.user.phone:
            raise ValidationError("M-Pesa needs whole shillings and a phone number on your account")
    p = Payment.objects.create(learner=learner, paid_by=request.user, **d)
    if p.method == "mpesa":
        try:
            p.checkout_request_id = mpesa.stk_push(
                request.user.phone, p.amount, learner.admission_no)["CheckoutRequestID"]
        except (OSError, KeyError, ValueError):
            p.status = "failed"
            p.save()
            return Response({"detail": "M-Pesa is unavailable, try again"}, status=502)
        p.save()
    return Response({"id": p.id, "status": p.status}, status=201)


@api_view(["POST"])
def confirm_bank(request, pk):
    require(request.user, "admin")  # bursar checks the bank statement first
    p = get_object_or_404(Payment, pk=pk, method="bank")
    if not money.complete(p.pk, p.bank_reference, request.user):
        raise ValidationError("Already processed")
    return Response(status=204)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def mpesa_callback(request, secret):
    expected = settings.MPESA_CALLBACK_SECRET
    if not expected or not constant_time_compare(secret, expected):
        return Response(status=404)
    try:
        cb = request.data["Body"]["stkCallback"]
        p = Payment.objects.get(checkout_request_id=cb["CheckoutRequestID"], method="mpesa")
        items = {i["Name"]: i.get("Value") for i in cb.get("CallbackMetadata", {}).get("Item", [])}
        # Never trust the callback alone: check amount, then ask Safaricom.
        if cb["ResultCode"] == 0:
            if items.get("Amount") == p.amount and mpesa.is_paid(p.checkout_request_id):
                money.complete(p.pk, str(items.get("MpesaReceiptNumber", "")))
        else:
            Payment.objects.filter(pk=p.pk, status="pending").update(status="failed")
    except (KeyError, TypeError, Payment.DoesNotExist):
        pass
    return Response({"ResultCode": 0, "ResultDesc": "Accepted"})
