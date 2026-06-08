from django.urls import path

from . import views

app_name = "recipes"

urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("recipes/add/", views.submit_recipe, name="submit_recipe"),
    path("categories/", views.categories, name="categories"),
    path("about/", views.about, name="about"),
    path("recipes/<slug:slug>/favorite/", views.toggle_favorite, name="toggle_favorite"),
    path("recipes/<slug:slug>/comments/", views.add_comment, name="add_comment"),
    path(
        "recipes/<slug:slug>/comments/<int:comment_id>/delete/",
        views.delete_comment,
        name="delete_comment",
    ),
    path(
        "recipes/<slug:slug>/comments/<int:comment_id>/<str:value>/",
        views.react_comment,
        name="react_comment",
    ),
    path("recipes/<slug:slug>/card-image.svg", views.recipe_card_image, name="recipe_card_image"),
    path("recipes/<slug:slug>/", views.recipe_detail, name="recipe_detail"),
]
