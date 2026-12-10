from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from . import models


@admin.register(models.User)
class SchoolUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("School", {"fields": ("role", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("School", {"fields": ("role", "phone")}),)


@admin.register(models.Entry)
class EntryAdmin(admin.ModelAdmin):
    """Add fee charges (negative, account=fees) or spends. No edits or deletes."""
    list_display = ("learner", "account", "amount", "note", "created_at")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register([models.Classroom, models.Learner, models.Assignment,
                     models.Submission, models.ExamResult])


@admin.register(models.Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("learner", "method", "purpose", "amount", "status", "bank_reference", "receipt")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
