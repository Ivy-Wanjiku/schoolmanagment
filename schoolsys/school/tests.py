from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Classroom, Entry, Learner, Payment, User


@override_settings(MPESA_CALLBACK_SECRET="s3cret")
class SchoolTests(APITestCase):
    def setUp(self):
        def user(name, role):
            return User.objects.create_user(name, password="x", role=role, phone="254700000000")
        self.teacher, self.parent = user("t", "teacher"), user("p", "parent")
        self.other, self.admin = user("o", "parent"), user("a", "admin")
        self.kid = user("k", "learner")
        room = Classroom.objects.create(name="Grade 4", teacher=self.teacher)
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
            "username": "admin@example.test",
            "password": "x",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["token"])

    def test_other_parent_cannot_see_child(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.url + "wallet/").status_code, 404)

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
