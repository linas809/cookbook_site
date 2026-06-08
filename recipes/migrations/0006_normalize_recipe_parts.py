from django.db import migrations, models
import django.db.models.deletion


def split_lines(value):
    return [line.strip() for line in (value or "").splitlines() if line.strip()]


def migrate_recipe_parts(apps, schema_editor):
    Recipe = apps.get_model("recipes", "Recipe")
    RecipeIngredient = apps.get_model("recipes", "RecipeIngredient")
    RecipeStep = apps.get_model("recipes", "RecipeStep")

    ingredient_rows = []
    step_rows = []

    for recipe in Recipe.objects.all().only("id", "ingredients", "steps"):
        ingredient_rows.extend(
            RecipeIngredient(recipe_id=recipe.id, position=index, text=text)
            for index, text in enumerate(split_lines(recipe.ingredients), start=1)
        )
        step_rows.extend(
            RecipeStep(recipe_id=recipe.id, position=index, text=text)
            for index, text in enumerate(split_lines(recipe.steps), start=1)
        )

    RecipeIngredient.objects.bulk_create(ingredient_rows)
    RecipeStep.objects.bulk_create(step_rows)


def restore_recipe_parts(apps, schema_editor):
    Recipe = apps.get_model("recipes", "Recipe")
    RecipeIngredient = apps.get_model("recipes", "RecipeIngredient")
    RecipeStep = apps.get_model("recipes", "RecipeStep")

    for recipe in Recipe.objects.all():
        ingredients = RecipeIngredient.objects.filter(recipe_id=recipe.id).order_by("position", "id")
        steps = RecipeStep.objects.filter(recipe_id=recipe.id).order_by("position", "id")
        recipe.ingredients = "\n".join(item.text for item in ingredients)
        recipe.steps = "\n".join(step.text for step in steps)
        recipe.save(update_fields=["ingredients", "steps"])


class Migration(migrations.Migration):

    dependencies = [
        ("recipes", "0005_comment_commentreaction"),
    ]

    operations = [
        migrations.CreateModel(
            name="RecipeIngredient",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("position", models.PositiveIntegerField(verbose_name="Порядок")),
                ("text", models.TextField(verbose_name="Ингредиент")),
                (
                    "recipe",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="ingredient_items",
                        to="recipes.recipe",
                        verbose_name="Рецепт",
                    ),
                ),
            ],
            options={
                "verbose_name": "Ингредиент рецепта",
                "verbose_name_plural": "Ингредиенты рецепта",
                "ordering": ["position", "id"],
            },
        ),
        migrations.CreateModel(
            name="RecipeStep",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("position", models.PositiveIntegerField(verbose_name="Порядок")),
                ("text", models.TextField(verbose_name="Шаг приготовления")),
                (
                    "recipe",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="step_items",
                        to="recipes.recipe",
                        verbose_name="Рецепт",
                    ),
                ),
            ],
            options={
                "verbose_name": "Шаг рецепта",
                "verbose_name_plural": "Шаги рецепта",
                "ordering": ["position", "id"],
            },
        ),
        migrations.RunPython(migrate_recipe_parts, restore_recipe_parts),
        migrations.RemoveField(model_name="recipe", name="ingredients"),
        migrations.RemoveField(model_name="recipe", name="steps"),
        migrations.AddConstraint(
            model_name="recipeingredient",
            constraint=models.UniqueConstraint(
                fields=("recipe", "position"),
                name="unique_recipe_ingredient_position",
            ),
        ),
        migrations.AddConstraint(
            model_name="recipestep",
            constraint=models.UniqueConstraint(
                fields=("recipe", "position"),
                name="unique_recipe_step_position",
            ),
        ),
    ]
