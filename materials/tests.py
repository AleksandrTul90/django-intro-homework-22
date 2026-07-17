from io import BytesIO

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from materials.models import Course, Lesson, Subscription
from materials.permissions import MODERATOR_GROUP_NAME
from users.models import User


def create_test_image(name="test.jpg"):
    file = BytesIO()
    Image.new("RGB", (10, 10), color="red").save(file, format="JPEG")
    file.seek(0)
    return SimpleUploadedFile(name, file.read(), content_type="image/jpeg")


class MaterialsAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="testpass123",
            first_name="Owner",
            last_name="User",
            is_active=True,
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="testpass123",
            first_name="Other",
            last_name="User",
            is_active=True,
        )
        self.moderator = User.objects.create_user(
            email="moderator@example.com",
            password="testpass123",
            first_name="Moderator",
            last_name="User",
            is_active=True,
        )
        self.moderator_group, _ = Group.objects.get_or_create(name=MODERATOR_GROUP_NAME)
        self.moderator.groups.add(self.moderator_group)

        self.course = Course.objects.create(
            title="Python Basics",
            description="Course description",
            preview=create_test_image("course.jpg"),
            owner=self.owner,
        )
        self.lesson = Lesson.objects.create(
            course=self.course,
            title="Lesson 1",
            description="Lesson description",
            preview=create_test_image("lesson.jpg"),
            video_link="https://www.youtube.com/watch?v=test123",
            owner=self.owner,
        )

        self.lesson_list_url = reverse("lesson-list-create")
        self.lesson_detail_url = reverse("lesson-detail", kwargs={"pk": self.lesson.pk})
        self.course_list_url = reverse("course-list")
        self.course_detail_url = reverse("course-detail", kwargs={"pk": self.course.pk})
        self.subscription_url = reverse("subscription")

        self.valid_lesson_data = {
            "course": self.course.pk,
            "title": "New Lesson",
            "description": "New lesson",
            "preview": create_test_image("new_lesson.jpg"),
            "video_link": "https://youtube.com/watch?v=abc",
        }

    def test_anonymous_cannot_access_lessons(self):
        response = self.client.get(self.lesson_list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_can_list_own_lessons(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.lesson_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_other_user_cannot_see_foreign_lessons(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(self.lesson_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_moderator_can_list_all_lessons(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.get(self.lesson_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_owner_can_create_lesson_with_youtube_link(self):
        self.client.force_authenticate(user=self.owner)
        data = self.valid_lesson_data.copy()
        data["title"] = "YouTube lesson"
        response = self.client.post(self.lesson_list_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Lesson.objects.count(), 2)

    def test_create_lesson_with_invalid_link_returns_error(self):
        self.client.force_authenticate(user=self.owner)
        data = self.valid_lesson_data.copy()
        data["title"] = "Invalid link lesson"
        data["video_link"] = "https://example.com/video"
        response = self.client.post(self.lesson_list_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("video_link", response.data)

    def test_moderator_cannot_create_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        data = self.valid_lesson_data.copy()
        response = self.client.post(self.lesson_list_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_retrieve_own_lesson(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.lesson_detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], self.lesson.title)

    def test_other_user_cannot_retrieve_foreign_lesson(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(self.lesson_detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_moderator_can_update_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.patch(
            self.lesson_detail_url, {"title": "Updated by moderator"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, "Updated by moderator")

    def test_owner_can_delete_own_lesson(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.delete(self.lesson_detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(pk=self.lesson.pk).exists())

    def test_moderator_cannot_delete_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.delete(self.lesson_detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_lessons_pagination(self):
        self.client.force_authenticate(user=self.owner)
        for i in range(15):
            Lesson.objects.create(
                course=self.course,
                title=f"Lesson {i + 2}",
                description="Desc",
                preview=create_test_image(f"lesson_{i}.jpg"),
                video_link="https://www.youtube.com/watch?v=test",
                owner=self.owner,
            )
        response = self.client.get(self.lesson_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 16)
        self.assertEqual(len(response.data["results"]), 10)

        response = self.client.get(self.lesson_list_url, {"page_size": 5})
        self.assertEqual(len(response.data["results"]), 5)

    def test_courses_pagination(self):
        self.client.force_authenticate(user=self.owner)
        for i in range(12):
            Course.objects.create(
                title=f"Course {i}",
                description="Desc",
                preview=create_test_image(f"course_{i}.jpg"),
                owner=self.owner,
            )
        response = self.client.get(self.course_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 13)
        self.assertEqual(len(response.data["results"]), 10)

    def test_course_is_subscribed_false_by_default(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(self.course_detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.course_detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["is_subscribed"])

    def test_subscription_create_and_delete(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.subscription_url, {"course_id": self.course.pk}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "подписка добавлена")
        self.assertTrue(
            Subscription.objects.filter(user=self.owner, course=self.course).exists()
        )

        course_response = self.client.get(self.course_detail_url)
        self.assertTrue(course_response.data["is_subscribed"])

        response = self.client.post(
            self.subscription_url, {"course_id": self.course.pk}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "подписка удалена")
        self.assertFalse(
            Subscription.objects.filter(user=self.owner, course=self.course).exists()
        )

    def test_subscription_invalid_course_returns_404(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(self.subscription_url, {"course_id": 99999})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_cannot_subscribe(self):
        response = self.client.post(
            self.subscription_url, {"course_id": self.course.pk}
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_can_create_course(self):
        self.client.force_authenticate(user=self.owner)
        data = {
            "title": "New course",
            "description": "Description",
            "preview": create_test_image("new_course.jpg"),
        }
        response = self.client.post(self.course_list_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_moderator_cannot_create_course(self):
        self.client.force_authenticate(user=self.moderator)
        data = {
            "title": "Moderator course",
            "description": "Description",
            "preview": create_test_image("mod_course.jpg"),
        }
        response = self.client.post(self.course_list_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
