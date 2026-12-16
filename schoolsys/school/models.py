from django.contrib.auth.models import AbstractUser
from django.db import models
import secrets


def generate_school_code():
    for _ in range(100):
        code = f"SCH-{secrets.randbelow(9000) + 1000}"
        if not School.objects.filter(code=code).exists():
            return code
    raise RuntimeError("Could not generate an unused school code.")


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin / Bursar"
        TEACHER = "teacher"
        PARENT = "parent"
        LEARNER = "learner"

    role = models.CharField(max_length=10, choices=Role.choices)
    phone = models.CharField(max_length=12, blank=True, help_text="2547XXXXXXXX")
    school = models.ForeignKey("School", null=True, blank=True, on_delete=models.PROTECT, related_name="users")

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [models.UniqueConstraint(fields=("school",), condition=models.Q(role="admin", is_superuser=False, school__isnull=False), name="one_school_admin_account")]


class SchoolRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    class SchoolType(models.TextChoices):
        PRIMARY = "primary", "Primary"
        JUNIOR = "junior", "Junior"
        SECONDARY = "secondary", "Secondary"
        OTHER = "other", "Other"

    class Ownership(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVATE = "private", "Private"

    school_name = models.CharField(max_length=160)
    town = models.CharField(max_length=120)
    school_type = models.CharField(max_length=20, choices=SchoolType.choices)
    ownership = models.CharField(max_length=10, choices=Ownership.choices)
    contact_name = models.CharField(max_length=120)
    position = models.CharField(max_length=120)
    phone = models.CharField(max_length=15)
    email = models.EmailField(max_length=254)
    learners_estimate = models.PositiveIntegerField(null=True, blank=True)
    message = models.TextField(blank=True, max_length=2000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.school_name} ({self.get_status_display()})"


class School(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"

    code = models.CharField(max_length=8, unique=True, default=generate_school_code, editable=False)
    name = models.CharField(max_length=160)
    town = models.CharField(max_length=120)
    level = models.CharField(max_length=20, choices=SchoolRequest.SchoolType.choices)
    ownership = models.CharField(max_length=10, choices=SchoolRequest.Ownership.choices)
    contact_name = models.CharField(max_length=120)
    position = models.CharField(max_length=120)
    phone = models.CharField(max_length=15)
    email = models.EmailField(max_length=254)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    request = models.OneToOneField(
        SchoolRequest, null=True, blank=True, on_delete=models.SET_NULL, related_name="school",
    )

    def __str__(self):
        return f"{self.name} ({self.code})"


class Classroom(models.Model):
    name = models.CharField(max_length=40)
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, limit_choices_to={"role": "teacher"})
    school = models.ForeignKey(School, null=True, blank=True, on_delete=models.PROTECT, related_name="classrooms")

    def __str__(self):
        return self.name


class Learner(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="learner")
    admission_no = models.CharField(max_length=20, unique=True)
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT, related_name="learners")
    parents = models.ManyToManyField(User, related_name="children", limit_choices_to={"role": "parent"})

    def __str__(self):
        return f"{self.admission_no} {self.user.get_full_name()}"


class Assignment(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    title = models.CharField(max_length=120)
    instructions = models.TextField()
    due_date = models.DateField()


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE)
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    answer = models.TextField()
    feedback = models.TextField(blank=True)

    class Meta:
        unique_together = ("assignment", "learner")


class ExamResult(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    exam = models.CharField(max_length=60)  # e.g. "Term 1 2027 Midterm"
    subject = models.CharField(max_length=40)
    score = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = ("learner", "exam", "subject")


class Entry(models.Model):
    """Money ledger. Balances are always the sum of entries, never edited by hand."""
    class Account(models.TextChoices):
        FEES = "fees"  # negative balance = amount owed
        POCKET = "pocket"
        SAVINGS = "savings"

    learner = models.ForeignKey(Learner, on_delete=models.PROTECT, related_name="entries")
    account = models.CharField(max_length=8, choices=Account.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    note = models.CharField(max_length=120)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        COMPLETED = "completed"
        FAILED = "failed"

    learner = models.ForeignKey(Learner, on_delete=models.PROTECT)
    paid_by = models.ForeignKey(User, on_delete=models.PROTECT)
    purpose = models.CharField(max_length=8, choices=[("fees", "Fees"), ("pocket", "Pocket money")])
    method = models.CharField(max_length=5, choices=[("mpesa", "M-Pesa"), ("bank", "Bank")])
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    checkout_request_id = models.CharField(max_length=80, null=True, blank=True, unique=True)
    bank_reference = models.CharField(max_length=60, null=True, blank=True, unique=True)
    receipt = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
