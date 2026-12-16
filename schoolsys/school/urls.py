from django.urls import path

from . import views

login_view = views.Login.as_view()
login_view.csrf_exempt = False
platform_admin_login_view = views.PlatformAdminLogin.as_view()
platform_admin_login_view.csrf_exempt = False

urlpatterns = [
    path("school-requests/", views.school_requests),
    path("csrf/", views.csrf_token),
    path("login/", login_view),
    path("platform-admin/login/", platform_admin_login_view),
    path("platform-admin/logout/", views.platform_admin_logout),
    path("platform-admin/summary/", views.platform_admin_summary),
    path("platform-admin/requests/", views.platform_admin_requests),
    path("platform-admin/requests/<int:pk>/", views.platform_admin_request_detail),
    path("platform-admin/requests/<int:pk>/status/", views.platform_admin_update_request_status),
    path("platform-admin/schools/", views.platform_admin_schools),
    path("platform-admin/schools/<int:pk>/", views.platform_admin_school_detail),
    path("platform-admin/schools/<int:pk>/status/", views.platform_admin_school_status),
    path("platform-admin/schools/<int:pk>/admin-account/", views.platform_admin_school_account),
    path("platform-admin/settings/profile/", views.platform_admin_profile),
    path("platform-admin/settings/password/", views.platform_admin_change_password),
    path("me/", views.me),
    path("logout/", views.logout),
    path("assignments/<int:pk>/submissions/", views.submissions),
    path("submissions/<int:pk>/feedback/", views.feedback),
    path("assignments/", views.assignments),
    path("assignments/<int:pk>/submit/", views.submit),
    path("learners/<int:learner_id>/results/", views.results),
    path("learners/<int:learner_id>/wallet/", views.wallet),
    path("learners/<int:learner_id>/save/", views.save_money),
    path("learners/<int:learner_id>/unsave/", views.unsave_money),
    path("learners/<int:learner_id>/pay/", views.pay),
    path("payments/<int:pk>/confirm/", views.confirm_bank),
    path("mpesa/callback/<str:secret>/", views.mpesa_callback),
]
