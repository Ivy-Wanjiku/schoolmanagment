from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.Login.as_view()),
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
