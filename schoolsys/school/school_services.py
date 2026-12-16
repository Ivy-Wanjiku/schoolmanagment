from django.db import transaction

from .models import School, SchoolRequest


@transaction.atomic
def create_school_for_request(school_request):
    """Create a school once, even if approval is repeated from either UI."""
    if school_request.status != SchoolRequest.Status.APPROVED:
        school_request.status = SchoolRequest.Status.APPROVED
        school_request.save(update_fields=["status"])
    school, _ = School.objects.get_or_create(
        request=school_request,
        defaults={
            "name": school_request.school_name,
            "town": school_request.town,
            "level": school_request.school_type,
            "ownership": school_request.ownership,
            "contact_name": school_request.contact_name,
            "position": school_request.position,
            "phone": school_request.phone,
            "email": school_request.email,
        },
    )
    return school
