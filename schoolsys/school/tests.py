from unittest.mock import patch

from django.conf import settings
from django.contrib import admin
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from .models import Classroom, Entry, Learner, Payment, School, SchoolRequest, User


@override_settings(MPESA_CALLBACK_SECRET="s3cret")
class SchoolTests(APITestCase):
    def setUp(self):
        self.school = School.objects.create(name="Mwangaza", town="Nairobi", level="primary", ownership="public", contact_name="Amina", position="Head", phone="254700000000", email="school@example.test")
        def user(name, role):
            return User.objects.create_user(name, password="x", role=role, phone="254700000000", school=self.school)
        self.teacher, self.parent = user("t", "teacher"), user("p", "parent")
        self.other, self.admin = user("o", "parent"), user("a", "admin")
        self.kid = user("k", "learner")
        room = Classroom.objects.create(name="Grade 4", teacher=self.teacher, school=self.school)
        self.learner = Learner.objects.create(user=self.kid, admission_no="A1", classroom=room)
        self.learner.parents.add(self.parent)
        self.url = f"/api/learners/{self.learner.id}/"

    def post(self, user, path, data=None):
        self.client.force_authenticate(user)
        return self.client.post(path, data or {}, format="json")

    def wallet(self):
        self.client.force_authenticate(self.parent)
        return self.client.get(self.url + "wallet/").data

    def test_login_accepts_unique_email(self):
        self.admin.email = "admin@example.test"
        self.admin.save(update_fields=["email"])
        response = self.client.post("/api/login/", {
            "school": self.school.code,
            "username": "admin@example.test",
            "password": "x",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["detail"], "Logged in.")
        self.assertEqual(response.data["role"], "admin")
        self.assertEqual(self.client.get("/api/me/").status_code, 200)

    def test_other_parent_cannot_see_child(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.url + "wallet/").status_code, 404)

    def test_school_admin_apis_are_scoped_to_the_linked_school(self):
        other_school = School.objects.create(name="Bahari", town="Mombasa", level="primary", ownership="private", contact_name="B", position="Head", phone="254700000001", email="bahari@example.test")
        other_teacher = User.objects.create_user("other-teacher", password="x", role="teacher", school=other_school)
        room = Classroom.objects.create(name="Grade 8", teacher=other_teacher, school=other_school)
        other_learner_user = User.objects.create_user("other-learner", password="x", role="learner", school=other_school)
        other_learner = Learner.objects.create(user=other_learner_user, admission_no="B1", classroom=room)
        self.client.force_authenticate(self.admin)
        profile = self.client.get("/api/me/").data
        self.assertEqual([entry["name"] for entry in profile["classrooms"]], ["Grade 4"])
        self.assertEqual(len(profile["learners"]), 1)
        self.assertEqual(self.client.get("/api/learners/{}/wallet/".format(other_learner.pk)).status_code, 404)

    def test_savings_rules(self):
        Entry.objects.create(learner=self.learner, account="pocket", amount=100, note="top up")
        self.assertEqual(self.post(self.kid, self.url + "save/", {"amount": 60}).status_code, 204)
        self.assertEqual(self.post(self.kid, self.url + "save/", {"amount": 60}).status_code, 400)
        self.assertEqual(self.post(self.kid, self.url + "unsave/", {"amount": 10}).status_code, 403)
        self.assertEqual(self.wallet()["savings"], "60")

    def test_bank_payment_needs_bursar_and_credits_once(self):
        res = self.post(self.parent, self.url + "pay/",
                        {"amount": 500, "purpose": "fees", "method": "bank", "bank_reference": "ft1"})
        confirm = f"/api/payments/{res.data['id']}/confirm/"
        self.assertEqual(self.post(self.parent, confirm).status_code, 403)
        self.assertEqual(self.post(self.admin, confirm).status_code, 204)
        self.assertEqual(self.post(self.admin, confirm).status_code, 400)
        self.assertEqual(self.wallet()["fees"], "500")

    @patch("school.mpesa.is_paid", return_value=True)
    @patch("school.mpesa.stk_push", return_value={"CheckoutRequestID": "c1"})
    def test_mpesa_callback_credits_once(self, *_):
        self.post(self.parent, self.url + "pay/", {"amount": 50, "purpose": "pocket", "method": "mpesa"})
        body = {"Body": {"stkCallback": {"CheckoutRequestID": "c1", "ResultCode": 0, "CallbackMetadata": {
            "Item": [{"Name": "Amount", "Value": 50}, {"Name": "MpesaReceiptNumber", "Value": "R1"}]}}}}
        self.assertEqual(self.post(None, "/api/mpesa/callback/wrong/", body).status_code, 404)
        self.post(None, "/api/mpesa/callback/s3cret/", body)
        self.post(None, "/api/mpesa/callback/s3cret/", body)
        self.assertEqual(self.wallet()["pocket"], "50")
        self.assertEqual(Payment.objects.get().status, "completed")

    def test_assignment_flow(self):
        room = self.learner.classroom.id
        res = self.post(self.teacher, "/api/assignments/", {
            "classroom": room, "title": "Fractions", "instructions": "Page 4", "due_date": "2027-01-20"})
        pk = res.data["id"]
        self.assertEqual(self.post(self.kid, f"/api/assignments/{pk}/submit/", {"answer": "1/2"}).status_code, 204)
        self.client.force_authenticate(self.teacher)
        work = self.client.get(f"/api/assignments/{pk}/submissions/").data[0]
        self.post(self.teacher, f"/api/submissions/{work['id']}/feedback/", {"feedback": "Well done"})
        self.assertEqual(self.post(self.kid, f"/api/assignments/{pk}/submit/", {"answer": "x"}).status_code, 400)
        self.client.force_authenticate(self.parent)
        self.assertEqual(self.client.get("/api/assignments/").data[0]["work"][0]["feedback"], "Well done")
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/assignments/").data, [])

    def test_role_restricted_api_actions(self):
        assignment_data = {
            "classroom": self.learner.classroom_id,
            "title": "Test", "instructions": "Work", "due_date": "2027-01-20",
        }
        for user in (self.admin, self.parent, self.kid):
            self.assertEqual(self.post(user, "/api/assignments/", assignment_data).status_code, 403)
        self.assertEqual(self.post(self.parent, self.url + "results/", {
            "exam": "Term 1", "subject": "Math", "score": 80,
        }).status_code, 403)
        self.assertEqual(self.post(self.teacher, self.url + "pay/", {
            "amount": 100, "purpose": "fees", "method": "bank", "bank_reference": "ref1",
        }).status_code, 403)
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.url + "wallet/").status_code, 401)

    def test_private_api_endpoints_require_authentication(self):
        checks = [
            ("get", "/api/me/"),
            ("post", "/api/logout/"),
            ("get", "/api/assignments/"),
            ("post", "/api/assignments/"),
            ("get", "/api/assignments/1/submissions/"),
            ("post", "/api/submissions/1/feedback/"),
            ("post", "/api/assignments/1/submit/"),
            ("get", self.url + "results/"),
            ("post", self.url + "results/"),
            ("get", self.url + "wallet/"),
            ("post", self.url + "save/"),
            ("post", self.url + "unsave/"),
            ("post", self.url + "pay/"),
            ("post", "/api/payments/1/confirm/"),
        ]
        for method, path in checks:
            response = getattr(self.client, method)(path, {}, format="json") if method == "post" else self.client.get(path)
            self.assertIn(response.status_code, (401, 403), f"{method.upper()} {path} was public")


class SchoolRequestTests(APITestCase):
    request_data = {
        "school_name": "Mwangaza School",
        "town": "Nairobi",
        "school_type": "primary",
        "ownership": "public",
        "contact_name": "Amina Otieno",
        "position": "Head teacher",
        "phone": "254712345678",
        "email": "amina@example.test",
        "learners_estimate": 350,
        "message": "Please contact me.",
    }

    def setUp(self):
        cache.clear()

    def test_valid_request_is_public_and_starts_pending(self):
        response = self.client.post("/api/school-requests/", self.request_data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(SchoolRequest.objects.get().status, SchoolRequest.Status.PENDING)
        self.assertEqual(SchoolRequest.objects.get().ownership, SchoolRequest.Ownership.PUBLIC)

    def test_ownership_is_required_and_limited_to_public_or_private(self):
        missing = {key: value for key, value in self.request_data.items() if key != "ownership"}
        self.assertEqual(self.client.post("/api/school-requests/", missing, format="json").status_code, 400)
        invalid = {**self.request_data, "ownership": "cooperative"}
        self.assertEqual(self.client.post("/api/school-requests/", invalid, format="json").status_code, 400)

    def test_bad_email_is_rejected(self):
        response = self.client.post("/api/school-requests/", {
            **self.request_data, "email": "not-an-email",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_bad_phone_is_rejected(self):
        response = self.client.post("/api/school-requests/", {
            **self.request_data, "phone": "123-abc",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_sixth_request_from_same_ip_is_rate_limited(self):
        cache.clear()
        responses = [self.client.post("/api/school-requests/", {
            **self.request_data, "school_name": f"School {index}",
        }, format="json") for index in range(6)]
        self.assertEqual([response.status_code for response in responses[:5]], [201] * 5)
        self.assertEqual(responses[5].status_code, 429)


class LoginProtectionTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_superuser_login_matches_wrong_password_error(self):
        User.objects.create_superuser(
            username="root", email="root@example.test", password="secret", role="admin",
        )
        wrong_password = self.client.post("/api/login/", {
            "school": "SCH-9999", "username": "root", "password": "incorrect",
        }, format="json")
        superuser = self.client.post("/api/login/", {
            "school": "SCH-9999", "username": "root", "password": "secret",
        }, format="json")
        self.assertEqual(wrong_password.status_code, 400)
        self.assertEqual(superuser.status_code, 400)
        self.assertEqual(superuser.data, wrong_password.data)

    def test_api_login_blocks_after_five_failed_attempts(self):
        responses = [self.client.post("/api/login/", {
            "username": "missing", "password": "incorrect",
        }, format="json") for _ in range(6)]
        self.assertEqual([response.status_code for response in responses[:5]], [400] * 5)
        self.assertEqual(responses[5].status_code, 429)


class SessionLoginTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.school = School.objects.create(name="Session School", town="Nairobi", level="primary", ownership="public", contact_name="Amina", position="Head", phone="254700000000", email="session@example.test")
        self.user = User.objects.create_user("session-user", password="correct", role="teacher", school=self.school)

    def login(self, client, keep_signed_in=False):
        return client.post("/api/login/", {
            "school": self.school.code,
            "username": self.user.username,
            "password": "correct",
            "keep_signed_in": keep_signed_in,
        }, format="json")

    def test_login_sets_secure_http_only_lax_session_cookie(self):
        response = self.login(self.client)
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(response.status_code, 200)
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["path"], "/")
        self.assertFalse(cookie["domain"])
        self.assertEqual(self.client.get("/api/me/").status_code, 200)

    def test_remember_me_uses_fourteen_days_and_default_uses_browser_session(self):
        ordinary_client = APIClient()
        ordinary = self.login(ordinary_client)
        ordinary_key = ordinary_client.cookies[settings.SESSION_COOKIE_NAME].value
        ordinary_session = Session.objects.get(session_key=ordinary_key).get_decoded()
        self.assertEqual(ordinary_session.get("_session_expiry"), 0)
        self.assertTrue(ordinary.cookies[settings.SESSION_COOKIE_NAME]["httponly"])

        remembered_client = APIClient()
        remembered = self.login(remembered_client, keep_signed_in=True)
        remembered_key = remembered_client.cookies[settings.SESSION_COOKIE_NAME].value
        remembered_session = Session.objects.get(session_key=remembered_key).get_decoded()
        self.assertEqual(remembered_session.get("_session_expiry"), 14 * 24 * 60 * 60)
        self.assertGreaterEqual(int(remembered.cookies[settings.SESSION_COOKIE_NAME]["max-age"]), 14 * 24 * 60 * 60)

    def test_logout_invalidates_the_server_session(self):
        self.login(self.client)
        session_key = self.client.cookies[settings.SESSION_COOKIE_NAME].value
        self.assertTrue(Session.objects.filter(session_key=session_key).exists())
        response = self.client.post("/api/logout/", {}, format="json")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Session.objects.filter(session_key=session_key).exists())
        self.assertEqual(self.client.get("/api/me/").status_code, 401)

    def test_login_requires_a_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        credentials = {"school": self.school.code, "username": self.user.username, "password": "correct"}
        self.assertEqual(client.post("/api/login/", credentials, format="json").status_code, 403)
        csrf_response = client.get("/api/csrf/")
        self.assertEqual(csrf_response.status_code, 200)
        token = csrf_response.data["csrfToken"]
        response = client.post(
            "/api/login/", credentials, format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)


class PlatformAdminTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.superuser = User.objects.create_superuser(
            username="platform-root", email="root@example.test", password="secret", role="admin",
        )
        self.school_admin = User.objects.create_user("school-admin", password="x", role="admin")
        self.teacher = User.objects.create_user("teacher-user", password="x", role="teacher")
        self.parent = User.objects.create_user("parent-user", password="x", role="parent")
        self.learner = User.objects.create_user("learner-user", password="x", role="learner")
        self.public_request = SchoolRequest.objects.create(
            school_name="Mwangaza School", town="Nairobi", school_type="primary",
            ownership="public", contact_name="Amina Otieno", position="Head teacher",
            phone="254712345678", email="amina@example.test", status="pending",
        )
        SchoolRequest.objects.create(
            school_name="Bahari Academy", town="Mombasa", school_type="secondary",
            ownership="private", contact_name="Peter Juma", position="Director",
            phone="254712345679", email="peter@example.test", status="approved",
        )

    def test_every_platform_admin_api_requires_a_superuser(self):
        paths = [
            ("get", "/api/platform-admin/summary/"),
            ("get", "/api/platform-admin/requests/"),
            ("get", f"/api/platform-admin/requests/{self.public_request.pk}/"),
            ("post", f"/api/platform-admin/requests/{self.public_request.pk}/status/"),
            ("post", "/api/platform-admin/logout/"),
            ("get", "/api/platform-admin/schools/"),
            ("get", "/api/platform-admin/schools/1/"),
            ("patch", "/api/platform-admin/schools/1/"),
            ("post", "/api/platform-admin/schools/1/status/"),
            ("get", "/api/platform-admin/schools/1/admin-account/"),
            ("post", "/api/platform-admin/schools/1/admin-account/"),
            ("get", "/api/platform-admin/settings/profile/"),
            ("patch", "/api/platform-admin/settings/profile/"),
            ("post", "/api/platform-admin/settings/password/"),
        ]
        for method, path in paths:
            response = getattr(self.client, method)(path, {"status": "approved"}, format="json") if method in {"post", "patch"} else self.client.get(path)
            self.assertIn(response.status_code, (401, 403), f"{method.upper()} {path} allowed anonymous access")

        self.client.force_authenticate(self.school_admin)
        for method, path in paths:
            response = getattr(self.client, method)(path, {"status": "approved"}, format="json") if method in {"post", "patch"} else self.client.get(path)
            self.assertEqual(response.status_code, 403, f"{method.upper()} {path} allowed a non-superuser")

    def test_platform_superuser_cannot_read_school_user_apis(self):
        self.client.force_authenticate(self.superuser)
        profile = self.client.get("/api/me/")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["learners"], [])
        for path in ("/api/assignments/",):
            self.assertEqual(self.client.get(path).status_code, 403, f"{path} exposed school user data")

    def test_superuser_login_is_separate_from_school_login(self):
        platform_login = self.client.post("/api/platform-admin/login/", {
            "username": "root@example.test", "password": "secret",
        }, format="json")
        self.assertEqual(platform_login.status_code, 200)
        self.assertTrue(platform_login.cookies[settings.SESSION_COOKIE_NAME]["httponly"])
        self.assertEqual(self.client.get("/api/me/").status_code, 200)
        self.assertTrue(self.client.get("/api/me/").data["is_superuser"])
        self.assertEqual(self.client.get("/api/platform-admin/summary/").status_code, 200)

        self.client.logout()
        superuser_school_login = self.client.post("/api/login/", {
            "school": "SCH-9999", "username": "platform-root", "password": "secret",
        }, format="json")
        self.assertEqual(superuser_school_login.status_code, 400)

        ordinary_platform_login = self.client.post("/api/platform-admin/login/", {
            "username": "school-admin", "password": "x",
        }, format="json")
        ordinary_wrong_password = self.client.post("/api/platform-admin/login/", {
            "username": "school-admin", "password": "wrong",
        }, format="json")
        self.assertEqual(ordinary_platform_login.data, ordinary_wrong_password.data)

    def test_platform_login_keeps_the_failed_login_limit(self):
        responses = [self.client.post("/api/platform-admin/login/", {
            "username": "absent", "password": "wrong",
        }, format="json") for _ in range(6)]
        self.assertEqual([response.status_code for response in responses[:5]], [400] * 5)
        self.assertEqual(responses[5].status_code, 429)

    def test_summary_and_request_records_use_only_school_request_data(self):
        self.client.force_authenticate(self.superuser)
        summary = self.client.get("/api/platform-admin/summary/")
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.data["requests"], {
            "total": 2, "pending": 1, "approved": 1, "rejected": 0,
        })
        self.assertEqual(sum(item["count"] for item in summary.data["ownership"]), 2)
        self.assertNotIn("users_by_role", summary.data)
        self.assertEqual(summary.data["schools"], {"total": 0, "active": 0, "suspended": 0})

        detail = self.client.get(f"/api/platform-admin/requests/{self.public_request.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertNotIn("learner", detail.data)
        self.assertNotIn("score", detail.data)
        self.assertNotIn("fees", detail.data)

    def test_superuser_can_change_request_status(self):
        self.client.force_authenticate(self.superuser)
        response = self.client.post(
            f"/api/platform-admin/requests/{self.public_request.pk}/status/",
            {"status": "rejected"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.public_request.refresh_from_db()
        self.assertEqual(self.public_request.status, SchoolRequest.Status.REJECTED)

    def test_approving_request_creates_a_linked_school_once(self):
        self.client.force_authenticate(self.superuser)
        path = f"/api/platform-admin/requests/{self.public_request.pk}/status/"
        first = self.client.post(path, {"status": "approved"}, format="json")
        second = self.client.post(path, {"status": "approved"}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(School.objects.filter(request=self.public_request).count(), 1)
        school = School.objects.get(request=self.public_request)
        self.assertRegex(school.code, r"^SCH-\d{4}$")
        self.assertEqual(school.name, self.public_request.school_name)
        self.assertEqual(school.email, self.public_request.email)

    def test_django_admin_approve_action_creates_a_school(self):
        model_admin = admin.site._registry[SchoolRequest]
        model_admin.mark_approved(None, SchoolRequest.objects.filter(pk=self.public_request.pk))
        self.assertEqual(School.objects.filter(request=self.public_request).count(), 1)

    def test_school_endpoints_support_search_edit_and_status(self):
        school = School.objects.create(
            name="Mwangaza School", town="Nairobi", level="primary", ownership="public",
            contact_name="Amina Otieno", position="Head teacher", phone="254712345678",
            email="amina@example.test",
        )
        self.client.force_authenticate(self.superuser)
        listing = self.client.get("/api/platform-admin/schools/?q=Mwangaza&status=active")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["count"], 1)
        detail = self.client.patch(f"/api/platform-admin/schools/{school.pk}/", {
            "town": "Kisumu", "contact_name": "New Contact",
        }, format="json")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["town"], "Kisumu")
        status = self.client.post(f"/api/platform-admin/schools/{school.pk}/status/", {
            "status": "suspended",
        }, format="json")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.data["status"], "suspended")

    def test_admin_can_create_exactly_one_school_account_and_it_logs_in_with_school_code(self):
        self.client.force_authenticate(self.superuser)
        self.client.post(f"/api/platform-admin/requests/{self.public_request.pk}/status/", {"status": "approved"}, format="json")
        school = School.objects.get(request=self.public_request)
        path = f"/api/platform-admin/schools/{school.pk}/admin-account/"
        created = self.client.post(path, {"username": "mwangaza-admin", "password": "a-long-random-password!"}, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        user = User.objects.get(username="mwangaza-admin")
        self.assertEqual(user.school, school)
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertNotIn("password", created.data)
        self.assertEqual(self.client.post(path, {"username": "second-admin", "password": "a-long-random-password!"}, format="json").status_code, 400)
        self.assertEqual(self.client.get(path).data, {"username": "mwangaza-admin"})
        self.client.logout()
        login = self.client.post("/api/login/", {"school": school.code, "username": "mwangaza-admin", "password": "a-long-random-password!"}, format="json")
        self.assertEqual(login.status_code, 200)

    def test_school_account_cannot_login_with_another_school_code(self):
        school = School.objects.create(name="A", town="Nairobi", level="primary", ownership="public", contact_name="A", position="Head", phone="254700000001", email="a@example.test")
        other = School.objects.create(name="B", town="Nairobi", level="primary", ownership="public", contact_name="B", position="Head", phone="254700000002", email="b@example.test")
        User.objects.create_user("a-admin", password="correct-password", role="admin", school=school)
        response = self.client.post("/api/login/", {"school": other.code, "username": "a-admin", "password": "correct-password"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"non_field_errors": ["Unable to log in with provided credentials."]})

    def test_profile_and_password_settings(self):
        self.client.force_authenticate(self.superuser)
        profile = self.client.patch("/api/platform-admin/settings/profile/", {
            "first_name": "Platform", "email": "platform@example.test",
        }, format="json")
        self.assertEqual(profile.status_code, 200)
        password = self.client.post("/api/platform-admin/settings/password/", {
            "current_password": "secret", "new_password": "new-safe-password-193!",
        }, format="json")
        self.assertEqual(password.status_code, 200)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.check_password("new-safe-password-193!"))

    def test_admin_login_blocks_after_five_failed_attempts(self):
        responses = [self.client.post("/admin/login/", {
            "username": "missing", "password": "incorrect",
        }) for _ in range(6)]
        self.assertEqual([response.status_code for response in responses[:5]], [200] * 5)
        self.assertEqual(responses[5].status_code, 429)
