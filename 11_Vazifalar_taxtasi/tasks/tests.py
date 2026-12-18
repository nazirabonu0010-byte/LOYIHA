from datetime import timedelta

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APITestCase

from users.models import User

from .models import Project, Task


class TaskTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.lead = User.objects.create_user("lola", "lola@test.uz", "x", role="lead")
        self.member = User.objects.create_user("ali", "ali@test.uz", "x")
        self.member2 = User.objects.create_user("vali", "vali@test.uz", "x")
        self.outsider = User.objects.create_user("sardor", "sardor@test.uz", "x")
        self.project = Project.objects.create(owner=self.lead, title="Sayt")
        self.project.members.add(self.lead, self.member, self.member2)
        self.public = Project.objects.create(owner=self.lead, title="Ochiq loyiha", is_public=True)
        self.public.members.add(self.lead)
        self.task = self.make_task("Dizayn", assignee=self.member)

    def make_task(self, title, project=None, **extra):
        return Task.objects.create(
            project=project or self.project, title=title, created_by=extra.pop("created_by", self.lead), **extra
        )

    def test_only_lead_creates_project(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post("/api/projects/", {"title": "Ilova"}).status_code, 403)
        self.client.force_authenticate(self.lead)
        response = self.client.post("/api/projects/", {"title": "Ilova"})
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data["members"], response.data["tasks_count"]), (["lola"], 0))

    def test_private_project_is_hidden(self):
        public_task = self.make_task("Hujjat", project=self.public)
        self.assertEqual(self.client.get("/api/projects/").data["count"], 1)
        self.assertEqual(self.client.get("/api/tasks/").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/").status_code, 404)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get("/api/tasks/").data["count"], 1)
        self.assertEqual(self.client.patch(f"/api/tasks/{public_task.pk}/", {"title": "X"}).status_code, 403)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get("/api/tasks/").data["count"], 2)
        self.assertEqual(self.client.get("/api/projects/").data["count"], 2)

    def test_owner_manages_members(self):
        add = f"/api/projects/{self.project.pk}/add-member/"
        remove = f"/api/projects/{self.project.pk}/remove-member/"
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(add, {"username": "sardor"}).status_code, 403)
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.post(add, {"username": "yoq"}).status_code, 400)
        self.assertIn("sardor", self.client.post(add, {"username": "sardor"}).data["members"])
        self.assertEqual(self.client.post(remove, {"username": "lola"}).status_code, 400)
        self.assertNotIn("ali", self.client.post(remove, {"username": "ali"}).data["members"])
        self.task.refresh_from_db()
        self.assertIsNone(self.task.assignee)

    def test_member_creates_task(self):
        data = {"project": self.project.pk, "title": "API yozish", "assignee": "vali", "priority": 3}
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.post("/api/tasks/", data).status_code, 400)
        self.client.force_authenticate(self.member)
        response = self.client.post("/api/tasks/", data)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data["created_by"], response.data["status"]), ("ali", "todo"))
        self.assertEqual(self.client.post("/api/tasks/", {**data, "assignee": "sardor"}).status_code, 400)
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        self.assertEqual(self.client.post("/api/tasks/", {**data, "due_date": past}).status_code, 400)

    def test_only_assignee_or_owner_finishes_task(self):
        url = f"/api/tasks/{self.task.pk}/"
        self.client.force_authenticate(self.member2)
        self.assertEqual(self.client.patch(url, {"status": "doing"}).status_code, 200)
        self.assertEqual(self.client.patch(url, {"status": "done"}).status_code, 400)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.patch(url, {"status": "done"}).data["status"], "done")

    def test_delete_rules(self):
        own = self.make_task("Mening vazifam", created_by=self.member)
        self.client.force_authenticate(self.member2)
        self.assertEqual(self.client.delete(f"/api/tasks/{own.pk}/").status_code, 403)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.delete(f"/api/tasks/{self.task.pk}/").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/tasks/{own.pk}/").status_code, 204)
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.delete(f"/api/tasks/{self.task.pk}/").status_code, 204)

    def test_attachment_is_private(self):
        url = f"/api/tasks/{self.task.pk}/"
        self.client.force_authenticate(self.member)
        upload = SimpleUploadedFile("reja.txt", b"Ish rejasi", content_type="text/plain")
        response = self.client.patch(url, {"attachment": upload}, format="multipart")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["has_attachment"])
        self.assertNotIn("attachment", response.data)
        self.assertEqual(b"".join(self.client.get(f"{url}download/").streaming_content), b"Ish rejasi")
        bad = SimpleUploadedFile("dastur.exe", b"MZ", content_type="application/octet-stream")
        self.assertEqual(self.client.patch(url, {"attachment": bad}, format="multipart").status_code, 400)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f"{url}download/").status_code, 404)

    def test_comments(self):
        public_task = self.make_task("Ochiq vazifa", project=self.public)
        url = f"/api/tasks/{public_task.pk}/comments/"
        self.client.force_authenticate(self.lead)
        self.assertEqual(self.client.post(url, {"text": "Boshladik"}).status_code, 201)
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.post(url, {"text": "Salom"}).status_code, 403)
        self.assertEqual([c["author"] for c in self.client.get(url).data], ["lola"])

    def test_filters_search_ordering(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        self.make_task("Eski xato", due_date=yesterday, priority=3)
        self.make_task("Tugagan", due_date=yesterday, status="done")
        self.client.force_authenticate(self.member)
        url = "/api/tasks/"
        self.assertEqual(self.client.get(url, {"mine": "true"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"overdue": "true"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"status": "done"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"priority": 3}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"assignee": "ali"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "xato"}).data["count"], 1)
        self.assertEqual(self.client.get(url).data["results"][0]["title"], "Eski xato")

    def test_pagination(self):
        for number in range(11):
            self.make_task(f"Vazifa {number}", project=self.public)
        data = self.client.get("/api/tasks/", {"page": 2}).data
        self.assertEqual((data["count"], len(data["results"])), (11, 1))
