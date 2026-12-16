from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from allauth.account.models import EmailAddress
from file.models import UpdateFile

User = get_user_model()


class UserIsolationTestCase(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username="user1", email="user1@example.com", password="password123"
        )
        self.user2 = User.objects.create_user(
            username="user2", email="user2@example.com", password="password123"
        )

        EmailAddress.objects.create(
            user=self.user1, email=self.user1.email, verified=True, primary=True
        )
        EmailAddress.objects.create(
            user=self.user2, email=self.user2.email, verified=True, primary=True
        )

        self.file1 = UpdateFile.objects.create(
            owner=self.user1, orginal_name="test.pdf"
        )

    def test_user_data_isolation(self):
        self.client.force_authenticate(user=self.user2)

        response = self.client.get("/api/files/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

        response = self.client.get(f"/api/files/{self.file1.id}/export/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_file_list_view(self):
        self.client.force_login(self.user1)
        response = self.client.get("/files/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTemplateUsed(response, "files.html")
