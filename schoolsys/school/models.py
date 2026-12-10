from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin / Bursar"
        TEACHER = "teacher"
        PARENT = "parent"
        LEARNER = "learner"

    role = models.CharField(max_length=10, choices=Role.choices)
    phone = models.CharField(max_length=12, blank=True, help_text="2547XXXXXXXX")


class Classroom(models.Model):
    name = models.CharField(max_length=40)
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, limit_choices_to={"role": "teacher"})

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
