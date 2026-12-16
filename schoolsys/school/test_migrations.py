from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class ApprovedRequestCreatesSchoolMigrationTests(TransactionTestCase):
    migrate_from = [("school", "0004_schoolrequest_ownership")]
    migrate_to = [("school", "0005_school")]

    def setUp(self):
        super().setUp()
        MigrationExecutor(connection).migrate(self.migrate_from)
        old_apps = MigrationExecutor(connection).loader.project_state(self.migrate_from).apps
        Request = old_apps.get_model("school", "SchoolRequest")
        self.request_id = Request.objects.create(
            school_name="Approved Legacy School", town="Nairobi", school_type="primary",
            ownership="public", contact_name="Legacy Contact", position="Head teacher",
            phone="254712345678", email="legacy@example.test", status="approved",
        ).pk
        MigrationExecutor(connection).migrate(self.migrate_to)

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
        super().tearDown()

    def test_migration_creates_a_linked_school_for_approved_requests(self):
        apps = MigrationExecutor(connection).loader.project_state(self.migrate_to).apps
        School = apps.get_model("school", "School")
        school = School.objects.get(request_id=self.request_id)
        self.assertEqual(school.name, "Approved Legacy School")
        self.assertEqual(school.status, "active")
        self.assertRegex(school.code, r"^SCH-\d{4}$")
