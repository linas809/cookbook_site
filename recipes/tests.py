from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import resolve, reverse

from .models import Category, Comment, Recipe, RecipeIngredient, RecipeStep
from .views import delete_comment


class DeleteCommentTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="pass",
        )
        self.category = Category.objects.create(name="Soups", slug="soups")
        self.recipe = Recipe.objects.create(
            title="Borshch",
            slug="borshch",
            description="Hot soup",
            cooking_time=45,
            category=self.category,
        )
        RecipeIngredient.objects.create(recipe=self.recipe, position=1, text="Beet")
        RecipeStep.objects.create(recipe=self.recipe, position=1, text="Cook")

    def test_delete_url_resolves_to_delete_view(self):
        comment = Comment.objects.create(recipe=self.recipe, text="Needs less salt")
        url = reverse(
            "recipes:delete_comment",
            kwargs={"slug": self.recipe.slug, "comment_id": comment.pk},
        )

        self.assertEqual(resolve(url).func, delete_comment)

    def test_superuser_deletes_comment_after_confirmation(self):
        comment = Comment.objects.create(recipe=self.recipe, text="Needs less salt")
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "recipes:delete_comment",
                kwargs={"slug": self.recipe.slug, "comment_id": comment.pk},
            ),
            {"confirm_delete_comment": "1"},
        )

        self.assertRedirects(response, reverse("recipes:recipe_detail", kwargs={"slug": self.recipe.slug}) + "#comments")
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_superuser_post_without_confirmation_keeps_comment(self):
        comment = Comment.objects.create(recipe=self.recipe, text="Needs less salt")
        self.client.force_login(self.admin)

        self.client.post(
            reverse(
                "recipes:delete_comment",
                kwargs={"slug": self.recipe.slug, "comment_id": comment.pk},
            )
        )

        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_superuser_sees_delete_confirmation_markup(self):
        Comment.objects.create(recipe=self.recipe, text="Needs less salt")
        self.client.force_login(self.admin)

        response = self.client.get(reverse("recipes:recipe_detail", kwargs={"slug": self.recipe.slug}))

        self.assertContains(response, 'data-delete-confirm')
        self.assertContains(response, 'data-open-delete-confirm')
