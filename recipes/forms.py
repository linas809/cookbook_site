from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Comment, Recipe, RecipeIngredient, RecipeStep


class SignUpForm(UserCreationForm):
    username = forms.CharField(label="Логин")
    password1 = forms.CharField(label="Пароль", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Повторите пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("username", "password1", "password2")


class RecipeSubmissionForm(forms.ModelForm):
    ingredients = forms.CharField(
        label="Ингредиенты",
        widget=forms.Textarea(attrs={"rows": 7}),
    )
    steps = forms.CharField(
        label="Шаги приготовления",
        widget=forms.Textarea(attrs={"rows": 7}),
    )

    class Meta:
        model = Recipe
        fields = (
            "title",
            "description",
            "ingredients",
            "steps",
            "cooking_time",
            "difficulty",
            "servings",
            "category",
            "image",
        )
        labels = {
            "title": "Название",
            "description": "Краткое описание",
            "ingredients": "Ингредиенты",
            "steps": "Шаги приготовления",
            "cooking_time": "Время приготовления, мин",
            "difficulty": "Сложность",
            "servings": "Количество порций",
            "category": "Категория",
            "image": "Изображение",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def save_recipe_parts(self, recipe):
        ingredient_lines = [
            line.strip()
            for line in self.cleaned_data["ingredients"].splitlines()
            if line.strip()
        ]
        step_lines = [
            line.strip()
            for line in self.cleaned_data["steps"].splitlines()
            if line.strip()
        ]

        recipe.ingredient_items.all().delete()
        recipe.step_items.all().delete()

        RecipeIngredient.objects.bulk_create(
            RecipeIngredient(recipe=recipe, position=index, text=text)
            for index, text in enumerate(ingredient_lines, start=1)
        )
        RecipeStep.objects.bulk_create(
            RecipeStep(recipe=recipe, position=index, text=text)
            for index, text in enumerate(step_lines, start=1)
        )


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("text",)
        labels = {
            "text": "Комментарий",
        }
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Поделитесь впечатлением или советом по рецепту...",
                }
            ),
        }
