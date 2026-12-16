from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from . import models
from .school_services import create_school_for_request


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


@admin.register(models.SchoolRequest)
class SchoolRequestAdmin(admin.ModelAdmin):
    list_display = ("school_name", "town", "school_type", "ownership", "contact_name", "phone", "email", "status", "created_at")
    list_filter = ("status", "ownership")
    search_fields = ("school_name", "town", "contact_name", "email")
    readonly_fields = (
        "school_name", "town", "school_type", "ownership", "contact_name", "position", "phone",
        "email", "learners_estimate", "message", "created_at",
    )
    fields = readonly_fields + ("status",)
    actions = ("mark_approved", "mark_rejected")

    @admin.action(description=_("Mark selected requests as approved"))
    def mark_approved(self, request, queryset):
        for school_request in queryset:
            create_school_for_request(school_request)

    @admin.action(description=_("Mark selected requests as rejected"))
    def mark_rejected(self, request, queryset):
        queryset.update(status=models.SchoolRequest.Status.REJECTED)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == models.SchoolRequest.Status.APPROVED:
            create_school_for_request(obj)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "town", "level", "ownership", "status", "created_at")
    list_filter = ("status", "ownership", "level")
    search_fields = ("name", "code", "town", "contact_name", "email")
    readonly_fields = ("code", "created_at", "request")
