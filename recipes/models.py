from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название")
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name


class Recipe(models.Model):
    DIFFICULTY_CHOICES = [
        ("easy", "Легко"),
        ("medium", "Средне"),
        ("hard", "Сложно"),
    ]

    title = models.CharField(max_length=200, verbose_name="Название")
    slug = models.SlugField(unique=True, verbose_name="URL")
    description = models.TextField(max_length=500, verbose_name="Краткое описание")
    cooking_time = models.PositiveIntegerField(verbose_name="Время готовки (мин)")
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default="easy",
        verbose_name="Сложность",
    )
    image = models.ImageField(
        upload_to="recipes/",
        blank=True,
        null=True,
        verbose_name="Изображение",
    )
    servings = models.PositiveIntegerField(default=2, verbose_name="Количество порций")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    views = models.PositiveIntegerField(default=0, verbose_name="Просмотры")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="submitted_recipes",
        verbose_name="Автор",
    )
    is_published = models.BooleanField(default=True, verbose_name="Опубликован")
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        verbose_name="Категория",
    )

    class Meta:
        verbose_name = "Рецепт"
        verbose_name_plural = "Рецепты"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def ingredients(self):
        return "\n".join(item.text for item in self.ingredient_items.all())

    @property
    def steps(self):
        return "\n".join(step.text for step in self.step_items.all())


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="ingredient_items",
        verbose_name="Рецепт",
    )
    position = models.PositiveIntegerField(verbose_name="Порядок")
    text = models.TextField(verbose_name="Ингредиент")

    class Meta:
        verbose_name = "Ингредиент рецепта"
        verbose_name_plural = "Ингредиенты рецепта"
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["recipe", "position"], name="unique_recipe_ingredient_position"),
        ]

    def __str__(self):
        return self.text


class RecipeStep(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="step_items",
        verbose_name="Рецепт",
    )
    position = models.PositiveIntegerField(verbose_name="Порядок")
    text = models.TextField(verbose_name="Шаг приготовления")

    class Meta:
        verbose_name = "Шаг рецепта"
        verbose_name_plural = "Шаги рецепта"
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["recipe", "position"], name="unique_recipe_step_position"),
        ]

    def __str__(self):
        return self.text[:80]


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorite_recipes",
        verbose_name="Пользователь",
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name="Рецепт",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Избранный рецепт"
        verbose_name_plural = "Избранные рецепты"
        unique_together = ("user", "recipe")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.recipe}"


class Comment(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Рецепт",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="recipe_comments",
        verbose_name="Автор",
    )
    text = models.TextField(max_length=1000, verbose_name="Комментарий")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ["-created_at"]

    @property
    def display_author(self):
        if self.author:
            return self.author.username
        return "гость"

    def __str__(self):
        return f"{self.display_author}: {self.text[:40]}"


class CommentReaction(models.Model):
    LIKE = "like"
    DISLIKE = "dislike"
    REACTION_CHOICES = [
        (LIKE, "Лайк"),
        (DISLIKE, "Дизлайк"),
    ]

    comment = models.ForeignKey(
        Comment,
        on_delete=models.CASCADE,
        related_name="reactions",
        verbose_name="Комментарий",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="comment_reactions",
        verbose_name="Пользователь",
    )
    session_key = models.CharField(max_length=40, blank=True, null=True, verbose_name="Сессия")
    value = models.CharField(max_length=7, choices=REACTION_CHOICES, verbose_name="Реакция")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата изменения")

    class Meta:
        verbose_name = "Реакция на комментарий"
        verbose_name_plural = "Реакции на комментарии"
        constraints = [
            models.UniqueConstraint(
                fields=["comment", "user"],
                condition=models.Q(user__isnull=False),
                name="unique_comment_reaction_user",
            ),
            models.UniqueConstraint(
                fields=["comment", "session_key"],
                condition=models.Q(session_key__isnull=False),
                name="unique_comment_reaction_session",
            ),
        ]

    def __str__(self):
        actor = self.user.username if self.user else self.session_key
        return f"{actor} - {self.comment_id} - {self.value}"
