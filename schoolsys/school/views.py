from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404
from django.utils.crypto import constant_time_compare
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import serializers
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.views import APIView
from django.middleware.csrf import get_token

from . import money, mpesa
from .login_protection import record_failed_login
from .models import Assignment, Classroom, ExamResult, Learner, Payment, School, SchoolRequest, Submission, User
from .school_services import create_school_for_request


class LoginIn(serializers.Serializer):
    school = serializers.CharField(max_length=8, required=False, allow_blank=True, default="")
    username = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    keep_signed_in = serializers.BooleanField(required=False, default=False)


class Login(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        serializer = LoginIn(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["username"].strip()
        if "@" in identifier:
            matches = User.objects.filter(email__iexact=identifier, is_active=True)
            if matches.count() == 1:
                identifier = matches.first().get_username()
            elif matches.count() > 1:
                return Response({"detail": "This email is linked to more than one account. Sign in with your username."}, status=400)

        user = authenticate(
            request=request._request,
            username=identifier,
            password=serializer.validated_data["password"],
        )
        school = School.objects.filter(code=serializer.validated_data["school"].strip().upper(), status=School.Status.ACTIVE).first()
        if user is None or user.is_superuser or not school or user.school_id != getattr(school, "id", None):
            if user is not None:
                record_failed_login(request, "api")
            return Response({"non_field_errors": [_("Unable to log in with provided credentials.")]}, status=400)

        auth_login(request._request, user)
        request._request.session.set_expiry(
            14 * 24 * 60 * 60 if serializer.validated_data["keep_signed_in"] else 0
        )
        return Response({"detail": "Logged in.", "role": user.role})


class PlatformAdminLogin(Login):
    def post(self, request, *args, **kwargs):
        serializer = LoginIn(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["username"].strip()
        if "@" in identifier:
            matches = User.objects.filter(email__iexact=identifier, is_active=True)
            if matches.count() == 1:
                identifier = matches.first().get_username()

        user = authenticate(
            request=request._request,
            username=identifier,
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_superuser:
            if user is not None:
                record_failed_login(request, "platform_api")
            return Response({"non_field_errors": [_("Unable to log in with provided credentials.")]}, status=400)

        auth_login(request._request, user)
        request._request.session.set_expiry(
            14 * 24 * 60 * 60 if serializer.validated_data["keep_signed_in"] else 0
        )
        return Response({"detail": "Logged in."})


class IsPlatformSuperuser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class PlatformRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolRequest
        fields = (
            "id", "school_name", "town", "school_type", "ownership", "contact_name",
            "position", "phone", "email", "learners_estimate", "message", "status", "created_at",
        )


class PlatformRequestStatusIn(serializers.Serializer):
    status = serializers.ChoiceField(choices=[SchoolRequest.Status.APPROVED, SchoolRequest.Status.REJECTED])


class PlatformSchoolSerializer(serializers.ModelSerializer):
    request_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = School
        fields = (
            "id", "name", "code", "town", "level", "ownership", "contact_name", "position",
            "phone", "email", "status", "created_at", "request_id",
        )
        read_only_fields = ("id", "code", "created_at", "request_id", "status")


class PlatformSchoolStatusIn(serializers.Serializer):
    status = serializers.ChoiceField(choices=[School.Status.ACTIVE, School.Status.SUSPENDED])


class SchoolAdminAccountIn(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=12, trim_whitespace=False)

    def validate_username(self, value):
        value = value.strip()
        if not value or User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Choose an unused username.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value


@api_view(["GET", "POST"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_school_account(request, pk):
    school = get_object_or_404(School, pk=pk)
    account = User.objects.filter(school=school, role=User.Role.ADMIN, is_superuser=False).order_by("id").first()
    if request.method == "GET":
        return Response({"username": account.username if account else None})
    if account:
        raise ValidationError({"detail": "This school already has an admin account."})
    if school.status != School.Status.ACTIVE:
        raise ValidationError({"detail": "Reactivate the school before creating an account."})
    serializer = SchoolAdminAccountIn(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        school = School.objects.select_for_update().get(pk=pk)
        if school.status != School.Status.ACTIVE:
            raise ValidationError({"detail": "Reactivate the school before creating an account."})
        if User.objects.filter(school=school, role=User.Role.ADMIN, is_superuser=False).exists():
            raise ValidationError({"detail": "This school already has an admin account."})
        values = serializer.validated_data
        account = User.objects.create_user(
            username=values["username"], password=values["password"], email=school.email,
            first_name=school.contact_name, role=User.Role.ADMIN, school=school,
        )
    return Response({"username": account.username, "school_code": school.code}, status=201)


class PlatformProfileIn(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False)
    email = serializers.EmailField(required=False, allow_blank=True)


class PlatformPasswordIn(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value


@api_view(["POST"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_logout(request):
    auth_logout(request._request)
    return Response(status=204)


@api_view(["GET"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_summary(request):
    request_counts = {}
    ownership_counts = {}
    type_counts = {}
    town_counts = {}
    facets = SchoolRequest.objects.values("status", "ownership", "school_type", "town").annotate(count=Count("id"))
    for row in facets:
        request_counts[row["status"]] = request_counts.get(row["status"], 0) + row["count"]
        ownership_counts[row["ownership"]] = ownership_counts.get(row["ownership"], 0) + row["count"]
        type_counts[row["school_type"]] = type_counts.get(row["school_type"], 0) + row["count"]
        town_counts[row["town"]] = town_counts.get(row["town"], 0) + row["count"]
    today = timezone.localdate()
    month_index = today.year * 12 + today.month - 1
    months = []
    month_keys = []
    for offset in range(11, -1, -1):
        index = month_index - offset
        year, month = divmod(index, 12)
        month += 1
        month_keys.append((year, month))
    first_year, first_month = month_keys[0]
    month_rows = SchoolRequest.objects.filter(
        created_at__date__gte=date(first_year, first_month, 1),
        created_at__date__lte=today,
    ).annotate(month_start=TruncMonth("created_at")).values("month_start").annotate(count=Count("id"))
    month_counts = {
        (row["month_start"].year, row["month_start"].month): row["count"]
        for row in month_rows
    }
    for year, month in month_keys:
        months.append({
            "month": f"{year:04d}-{month:02d}",
            "label": date(year, month, 1).strftime("%b %Y"),
            "count": month_counts.get((year, month), 0),
        })
    school_counts = School.objects.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(status=School.Status.ACTIVE)),
        suspended=Count("id", filter=Q(status=School.Status.SUSPENDED)),
    )
    school_month_rows = School.objects.filter(
        created_at__date__gte=date(first_year, first_month, 1),
        created_at__date__lte=today,
    ).annotate(month_start=TruncMonth("created_at")).values("month_start").annotate(count=Count("id"))
    school_month_counts = {
        (row["month_start"].year, row["month_start"].month): row["count"]
        for row in school_month_rows
    }
    return Response({
        "admin_username": request.user.get_username(),
        "requests": {
            "total": sum(request_counts.values()),
            "pending": request_counts.get(SchoolRequest.Status.PENDING, 0),
            "approved": request_counts.get(SchoolRequest.Status.APPROVED, 0),
            "rejected": request_counts.get(SchoolRequest.Status.REJECTED, 0),
        },
        "schools": {
            "total": school_counts["total"],
            "active": school_counts["active"],
            "suspended": school_counts["suspended"],
        },
        "new_schools_per_month": [
            {"month": f"{year:04d}-{month:02d}", "label": date(year, month, 1).strftime("%b %Y"),
             "count": school_month_counts.get((year, month), 0)}
            for year, month in month_keys
        ],
        "requests_per_month": months,
        "ownership": [
            {"ownership": ownership, "count": ownership_counts.get(ownership, 0)}
            for ownership in SchoolRequest.Ownership.values
        ],
        "school_types": [
            {"school_type": school_type, "label": label, "count": type_counts.get(school_type, 0)}
            for school_type, label in SchoolRequest.SchoolType.choices
        ],
        "towns": [{"town": town, "count": count} for town, count in sorted(town_counts.items(), key=lambda item: (-item[1], item[0]))],
    })


@api_view(["GET"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_schools(request):
    records = School.objects.select_related("request").all()
    query = request.query_params.get("q", "").strip()[:120]
    if query:
        records = records.filter(
            Q(name__icontains=query) | Q(code__icontains=query) | Q(town__icontains=query)
            | Q(contact_name__icontains=query) | Q(email__icontains=query)
        )
    status = request.query_params.get("status", "")
    if status:
        if status not in School.Status.values:
            raise ValidationError({"status": "Select a valid status."})
        records = records.filter(status=status)
    return Response({
        "count": records.count(),
        "results": PlatformSchoolSerializer(records.order_by("name", "id"), many=True).data,
    })


@api_view(["GET", "PATCH"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_school_detail(request, pk):
    record = get_object_or_404(School, pk=pk)
    if request.method == "PATCH":
        serializer = PlatformSchoolSerializer(record, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        record.refresh_from_db()
    return Response(PlatformSchoolSerializer(record).data)


@api_view(["POST"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_school_status(request, pk):
    status = valid(PlatformSchoolStatusIn, request.data)["status"]
    School.objects.filter(pk=pk).update(status=status)
    record = get_object_or_404(School.objects.select_related("request"), pk=pk)
    return Response(PlatformSchoolSerializer(record).data)


@api_view(["GET", "PATCH"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_profile(request):
    user = request.user
    if request.method == "PATCH":
        serializer = PlatformProfileIn(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(user, field, value)
        user.save(update_fields=list(serializer.validated_data.keys()))
    return Response({"username": user.username, "first_name": user.first_name,
                     "last_name": user.last_name, "email": user.email})


@api_view(["POST"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_change_password(request):
    serializer = PlatformPasswordIn(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    user = request.user
    if not user.check_password(serializer.validated_data["current_password"]):
        raise ValidationError({"current_password": "Current password is incorrect."})
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])
    update_session_auth_hash(request._request, user)
    return Response({"detail": "Password updated."})


@api_view(["GET"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_requests(request):
    records = SchoolRequest.objects.all()
    query = request.query_params.get("q", "").strip()[:120]
    if query:
        records = records.filter(
            Q(school_name__icontains=query) | Q(town__icontains=query)
            | Q(contact_name__icontains=query) | Q(email__icontains=query)
        )
    for field, choices in (
        ("status", SchoolRequest.Status.values),
        ("ownership", SchoolRequest.Ownership.values),
        ("school_type", SchoolRequest.SchoolType.values),
    ):
        value = request.query_params.get(field)
        if value:
            if value not in choices:
                raise ValidationError({field: "Select a valid filter."})
            records = records.filter(**{field: value})
    town = request.query_params.get("town", "").strip()[:120]
    if town:
        records = records.filter(town__iexact=town)

    try:
        page = max(1, int(request.query_params.get("page", "1")))
        page_size = min(100, max(1, int(request.query_params.get("page_size", "25"))))
    except ValueError:
        raise ValidationError({"page": "Page and page_size must be integers."})
    total = records.count()
    results = records.order_by("-created_at", "-id")[(page - 1) * page_size:page * page_size]
    return Response({
        "count": total,
        "page": page,
        "page_size": page_size,
        "results": PlatformRequestSerializer(results, many=True).data,
    })


@api_view(["GET"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_request_detail(request, pk):
    record = get_object_or_404(SchoolRequest, pk=pk)
    return Response(PlatformRequestSerializer(record).data)


@api_view(["POST"])
@permission_classes([IsPlatformSuperuser])
def platform_admin_update_request_status(request, pk):
    status = valid(PlatformRequestStatusIn, request.data)["status"]
    with transaction.atomic():
        record = get_object_or_404(SchoolRequest.objects.select_for_update(), pk=pk)
        if status == SchoolRequest.Status.APPROVED:
            school = create_school_for_request(record)
        else:
            record.status = status
            record.save(update_fields=["status"])
            school = None
    data = PlatformRequestSerializer(record).data
    if school:
        data["school_code"] = school.code
    return Response(data)


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_token(request):
    return Response({"csrfToken": get_token(request._request)})


def learners_for(user):
    """The one place that decides who can see which child."""
    if user.role == "admin":
        return Learner.objects.filter(classroom__school=user.school)
    if user.role == "teacher":
        return Learner.objects.filter(classroom__teacher=user, classroom__school=user.school)
    if user.role == "parent":
        return user.children.filter(classroom__school=user.school)
    return Learner.objects.filter(user=user, classroom__school=user.school)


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


class SchoolRequestIn(serializers.ModelSerializer):
    phone = serializers.RegexField(r"^\d{9,15}$", max_length=15)
    learners_estimate = serializers.IntegerField(required=False, allow_null=True, min_value=1)

    class Meta:
        model = SchoolRequest
        fields = (
            "school_name", "town", "school_type", "ownership", "contact_name", "position",
            "phone", "email", "learners_estimate", "message",
        )


class SchoolRequestThrottle(SimpleRateThrottle):
    scope = "school_request"
    rate = "5/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([SchoolRequestThrottle])
def school_requests(request):
    serializer = SchoolRequestIn(data=request.data)
    serializer.is_valid(raise_exception=True)
    school_request = serializer.save()
    return Response({"id": school_request.id, "status": school_request.status}, status=201)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    u = request.user
    if u.is_superuser:
        return Response({
            "name": u.get_full_name() or u.username,
            "role": u.role,
            "is_superuser": True,
            "classrooms": [],
            "learners": [],
        })
    if not u.school_id or u.school.status != School.Status.ACTIVE:
        raise PermissionDenied()
    rooms = Classroom.objects.filter(school=u.school, teacher=u) if u.role == "teacher" else Classroom.objects.filter(school=u.school) if u.role == "admin" else Classroom.objects.none()
    room_data = list(rooms.values("id", "name"))
    learners = learners_for(u).select_related("user", "classroom")
    data = {"name": u.get_full_name() or u.username, "role": u.role, "is_superuser": u.is_superuser,
            "classrooms": room_data, "learners": [
        {"id": l.id, "name": l.user.get_full_name(), "classroom": l.classroom.name}
        for l in learners]}
    if u.role == "admin":
        data["parents"] = [{
            "name": parent.get_full_name() or parent.username,
            "email": parent.email,
            "phone": parent.phone,
            "learners": [child.user.get_full_name() or child.user.username for child in parent.children.filter(classroom__school=u.school).select_related("user")],
        } for parent in User.objects.filter(role="parent", school=u.school).prefetch_related("children__user")]
        data["teachers"] = [{
            "name": teacher.get_full_name() or teacher.username,
            "email": teacher.email,
            "classrooms": list(teacher.classroom_set.filter(school=u.school).values_list("name", flat=True)),
        } for teacher in User.objects.filter(role="teacher", school=u.school).prefetch_related("classroom_set")]
    return Response(data)


@api_view(["GET", "POST"])
def assignments(request):
    u = request.user
    if request.method == "POST":
        require(u, "teacher")
        d = valid(AssignmentIn, request.data)
        room = get_object_or_404(Classroom, pk=d.pop("classroom"), teacher=u, school=u.school)
        return Response({"id": Assignment.objects.create(classroom=room, **d).id}, status=201)
    children = list(learners_for(u).select_related("user"))
    rooms = [c.classroom_id for c in children]
    if u.role == "teacher":
        rooms = Classroom.objects.filter(teacher=u, school=u.school)
    elif u.role == "admin":
        rooms = Classroom.objects.filter(school=u.school)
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
    assignment = get_object_or_404(Assignment, pk=pk, classroom=learner.classroom, classroom__school=request.user.school)
    if Submission.objects.filter(assignment=assignment, learner=learner).exclude(feedback="").exists():
        raise ValidationError("Your teacher has already marked this")
    Submission.objects.update_or_create(assignment=assignment, learner=learner,
                                        defaults=valid(SubmissionIn, request.data))
    return Response(status=204)


@api_view(["GET"])
def submissions(request, pk):
    require(request.user, "teacher")
    assignment = get_object_or_404(Assignment, pk=pk, classroom__teacher=request.user, classroom__school=request.user.school)
    return Response([{"id": w.id, "learner": w.learner.user.get_full_name(),
                      "answer": w.answer, "feedback": w.feedback}
                     for w in assignment.submission_set.select_related("learner__user")])


@api_view(["POST"])
def feedback(request, pk):
    require(request.user, "teacher")
    work = get_object_or_404(Submission, pk=pk, assignment__classroom__teacher=request.user, assignment__classroom__school=request.user.school)
    work.feedback = valid(FeedbackIn, request.data)["feedback"]
    work.save(update_fields=["feedback"])
    return Response(status=204)


@api_view(["POST"])
def logout(request):
    if request.auth is not None:
        request.auth.delete()
    auth_logout(request._request)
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
    p = get_object_or_404(Payment, pk=pk, method="bank", learner__classroom__school=request.user.school)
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
