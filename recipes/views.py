from django.utils import timezone
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.http import HttpResponse
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify

from .forms import CommentForm, RecipeSubmissionForm, SignUpForm
from .models import Category, Comment, CommentReaction, Favorite, Recipe


def recipe_comments_redirect(recipe):
    return redirect(f"{reverse('recipes:recipe_detail', kwargs={'slug': recipe.slug})}#comments")


RECIPE_PHOTO_FALLBACKS = {
    "domashnii-borsh": "https://t4.ftcdn.net/jpg/09/31/30/77/360_F_931307775_GINWtmdfaWAuxiDTNvvviqubWb3hf0fE.jpg",
    "kuritsa-v-slivochnom-souse": "https://images.news.ru/2026/01/30/tH4hjmupVrbA6L3znV7wPsGO3FQJNE5EvcmB4AOT_780.png",
    "tomatnaya-pasta-s-bazilikom": "https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=900&q=82",
    "syrniki-s-vanilyu": "https://images.gastronom.ru/vhz_Wy5TL2VTuqImzr6kUGM7MybSvUDUeX_ZF1QJFcY/pr:recipe-cover-image/g:ce/rs:auto:0:0:0/L2Ntcy9hbGwtaW1hZ2VzLzcxOGY1MjBjLWFjYjItNGJiMy04YTJiLThmOTg0NThjZTg5Mi5qcGc.webp",
    "krem-sup-iz-tykvy": "https://i.ytimg.com/vi/EZlKj8TTeI8/maxresdefault.jpg",
    "grecheskii-salat": "https://avatars.mds.yandex.net/i?id=0af5a8a012ed33495d03e9a9e995c3d3_l-7757621-images-thumbs&n=13",
    "shokoladnyi-brauni": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=900&q=82",
    "bliny-na-moloke": "https://avatars.mds.yandex.net/i?id=dc08fd747b65321f4dd8fbfda351bd5df39fb930-2829628-images-thumbs&n=13",
    "shahshuka": "https://images.news.ru/photo/caa08b60-04c1-11f0-9b1d-ac1f6bad3ff4_930.jpg",
    "baked-chicken-potatoes": "https://fissman.ru/upload/dev2fun.imagecompress/webp/iblock/f1d/6olvnynfpo6re8x7nd965xyw2qmfuv58/kurica_s_kartoshkoj_v_duhovke.webp",
    "beef-buckwheat-mushrooms": "https://static.1000.menu/img/content-v2/43/63/3573/grechka-s-myasom-i-gribami-na-skovorode_1695780005_24_max.jpg",
    "krabSalat": "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=900&q=82",
    "recipe": "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=900&q=82",
    "supik": "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=82",
}

RECIPE_KIND_PHOTO_FALLBACKS = {
    "soup": "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=82",
    "salad": "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=900&q=82",
    "dessert": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=900&q=82",
    "breakfast": "https://images.unsplash.com/photo-1528207776546-365bb710ee93?auto=format&fit=crop&w=900&q=82",
    "pasta": "https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=900&q=82",
    "chicken": "https://images.unsplash.com/photo-1598515214211-89d3c73ae83b?auto=format&fit=crop&w=900&q=82",
    "meat": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=900&q=82",
    "plate": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=900&q=82",
}


def recipe_card_image_url(recipe):
    if recipe.image:
        return recipe.image.url
    return RECIPE_PHOTO_FALLBACKS.get(
        recipe.slug,
        RECIPE_KIND_PHOTO_FALLBACKS[recipe_visual_kind(recipe)],
    )


def attach_card_images(recipes):
    for recipe in recipes:
        recipe.card_image_url = recipe_card_image_url(recipe)
    return recipes


def recipe_visual_kind(recipe):
    text = f"{recipe.title} {recipe.category.name}".casefold()
    if any(word in text for word in ("борщ", "суп")):
        return "soup"
    if any(word in text for word in ("салат", "греческий", "краб")):
        return "salad"
    if any(word in text for word in ("брауни", "десерт", "шоколад")):
        return "dessert"
    if any(word in text for word in ("сырник", "блин", "завтрак")):
        return "breakfast"
    if any(word in text for word in ("паста", "базилик")):
        return "pasta"
    if any(word in text for word in ("курица", "картофель")):
        return "chicken"
    if any(word in text for word in ("говядина", "греч", "гриб")):
        return "meat"
    return "plate"


def recipe_card_image(request, slug):
    recipes = Recipe.objects.select_related("category")
    if not request.user.is_superuser:
        if request.user.is_authenticated:
            recipes = recipes.filter(Q(is_published=True) | Q(author=request.user))
        else:
            recipes = recipes.filter(is_published=True)

    recipe = get_object_or_404(recipes, slug=slug)
    title = recipe.title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    category = recipe.category.name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    kind = recipe_visual_kind(recipe)

    palettes = {
        "soup": ("#f8c7a8", "#a9412f", "#f7a23b"),
        "salad": ("#dbeac0", "#4f7b46", "#e6b948"),
        "dessert": ("#e5c1aa", "#5a3025", "#c9694f"),
        "breakfast": ("#ffe3a6", "#b56b35", "#f2b84b"),
        "pasta": ("#f5d88a", "#cc4d36", "#4f7b46"),
        "chicken": ("#f1cf9d", "#8f4a2f", "#cc4d36"),
        "meat": ("#dac3a4", "#6b3f2a", "#4f7b46"),
        "plate": ("#f7dfbd", "#cc4d36", "#4f7b46"),
    }
    bg, main, accent = palettes[kind]

    motifs = {
        "soup": """
            <path d="M176 230c14 70 82 108 176 108s162-38 176-108H176Z" fill="#fffdf8"/>
            <ellipse cx="352" cy="230" rx="176" ry="42" fill="{main}"/>
            <path d="M286 150c-22-30 32-42 8-74M356 150c-22-30 32-42 8-74M426 150c-22-30 32-42 8-74" fill="none" stroke="#fff8ed" stroke-width="12" stroke-linecap="round"/>
            <circle cx="302" cy="224" r="15" fill="{accent}"/><circle cx="382" cy="216" r="12" fill="#fff8ed"/><circle cx="440" cy="232" r="10" fill="{accent}"/>
        """,
        "salad": """
            <path d="M190 242c24 64 88 96 162 96s138-32 162-96H190Z" fill="#fffdf8"/>
            <ellipse cx="352" cy="238" rx="162" ry="40" fill="{main}"/>
            <path d="M260 218c22-58 78-36 84 2M344 218c12-64 82-58 94-4M416 226c26-42 70-22 80 10" fill="{accent}" opacity=".9"/>
            <circle cx="318" cy="225" r="16" fill="#cc4d36"/><circle cx="394" cy="230" r="14" fill="#fff8ed"/>
        """,
        "dessert": """
            <rect x="214" y="154" width="276" height="162" rx="24" fill="{main}"/>
            <path d="M236 194h232M236 250h232M306 154v162M398 154v162" stroke="#fff8ed" stroke-width="10" opacity=".34"/>
            <circle cx="292" cy="212" r="13" fill="{accent}"/><circle cx="408" cy="188" r="12" fill="{accent}"/><circle cx="372" cy="270" r="11" fill="#fff8ed"/>
        """,
        "breakfast": """
            <ellipse cx="352" cy="282" rx="166" ry="44" fill="#fffdf8"/>
            <ellipse cx="352" cy="252" rx="118" ry="34" fill="{main}"/>
            <ellipse cx="352" cy="224" rx="126" ry="36" fill="{accent}"/>
            <ellipse cx="352" cy="198" rx="112" ry="32" fill="#fff8ed"/>
            <path d="M392 190c18 20 12 52-20 68" fill="none" stroke="{main}" stroke-width="12" stroke-linecap="round"/>
            <circle cx="304" cy="196" r="12" fill="#cc4d36"/>
        """,
        "pasta": """
            <ellipse cx="352" cy="278" rx="168" ry="48" fill="#fffdf8"/>
            <path d="M242 238c50-82 78 80 128-4s86 76 132-4M248 270c62-74 90 58 152-12 48-54 72 30 98-8" fill="none" stroke="{accent}" stroke-width="16" stroke-linecap="round"/>
            <circle cx="300" cy="232" r="14" fill="{main}"/><circle cx="424" cy="258" r="13" fill="{main}"/>
            <path d="M418 186c34-42 68-12 58 30-38 6-58-6-58-30Z" fill="{main}"/>
        """,
        "chicken": """
            <ellipse cx="352" cy="282" rx="172" ry="44" fill="#fffdf8"/>
            <path d="M276 238c16-58 94-88 144-34 54 58-10 110-78 98-54-10-80-20-66-64Z" fill="{main}"/>
            <path d="M428 208l72-48" stroke="{main}" stroke-width="28" stroke-linecap="round"/>
            <circle cx="512" cy="152" r="18" fill="#fff8ed"/><circle cx="536" cy="174" r="18" fill="#fff8ed"/>
            <circle cx="288" cy="286" r="18" fill="{accent}"/><circle cx="468" cy="284" r="16" fill="{accent}"/>
        """,
        "meat": """
            <ellipse cx="352" cy="284" rx="170" ry="42" fill="#fffdf8"/>
            <path d="M254 240c34-72 164-92 220-16 42 58-36 92-112 86-82-6-138-24-108-70Z" fill="{main}"/>
            <path d="M312 236c54-26 104-18 132 18" fill="none" stroke="#fff8ed" stroke-width="12" stroke-linecap="round" opacity=".55"/>
            <circle cx="284" cy="280" r="18" fill="{accent}"/><circle cx="472" cy="272" r="15" fill="{accent}"/>
        """,
        "plate": """
            <ellipse cx="352" cy="260" rx="166" ry="58" fill="#fffdf8"/>
            <ellipse cx="352" cy="254" rx="92" ry="32" fill="{main}"/>
            <circle cx="320" cy="242" r="16" fill="{accent}"/><circle cx="388" cy="260" r="14" fill="{accent}"/>
        """,
    }
    motif = motifs[kind].format(main=main, accent=accent)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="540" viewBox="0 0 900 540" role="img" aria-label="{title}">
        <rect width="900" height="540" fill="{bg}"/>
        <circle cx="104" cy="86" r="126" fill="#fffdf8" opacity=".36"/>
        <circle cx="812" cy="454" r="190" fill="#fffdf8" opacity=".28"/>
        <g transform="translate(98 44)">{motif}</g>
        <rect x="58" y="382" width="784" height="104" rx="8" fill="#fffdf8" opacity=".88"/>
        <text x="90" y="426" fill="#2f241d" font-family="Georgia, 'Times New Roman', serif" font-size="32" font-weight="700">{title}</text>
        <text x="90" y="462" fill="#725f53" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="20" font-weight="700">{category}</text>
    </svg>"""
    return HttpResponse(svg, content_type="image/svg+xml")


def filter_text_casefold(queryset, field_name, query):
    normalized_query = query.casefold()
    matching_ids = [
        recipe.pk
        for recipe in queryset
        if normalized_query in getattr(recipe, field_name).casefold()
    ]
    return queryset.filter(pk__in=matching_ids)


def home(request):
    recipes = Recipe.objects.select_related("category").prefetch_related("ingredient_items").filter(is_published=True)
    categories = Category.objects.all().order_by("name")
    recipe_of_day_id = None
    recipe_of_day_ids = list(recipes.order_by("id").values_list("id", flat=True))

    if recipe_of_day_ids:
        day_index = timezone.localdate().toordinal() % len(recipe_of_day_ids)
        recipe_of_day_id = recipe_of_day_ids[day_index]

    category_slug = request.GET.get("category", "").strip()
    if category_slug:
        recipes = recipes.filter(category__slug=category_slug)

    search_query = request.GET.get("q", "").strip()
    if search_query:
        recipes = filter_text_casefold(recipes, "title", search_query)

    ingredient_query = request.GET.get("ingredient", "").strip()
    if ingredient_query:
        recipes = recipes.filter(ingredient_items__text__icontains=ingredient_query).distinct()

    max_time = request.GET.get("max_time", "").strip()
    if max_time.isdigit():
        recipes = recipes.filter(cooking_time__lte=int(max_time))

    difficulty = request.GET.get("difficulty", "").strip()
    difficulty_values = {value for value, _ in Recipe.DIFFICULTY_CHOICES}
    if difficulty in difficulty_values:
        recipes = recipes.filter(difficulty=difficulty)

    if recipe_of_day_id:
        recipes = recipes.order_by(
            Case(
                When(pk=recipe_of_day_id, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            "-created_at",
        )

    return render(
        request,
        "recipes/home.html",
        {
            "recipes": attach_card_images(recipes),
            "categories": categories,
            "current_category": category_slug,
            "current_difficulty": difficulty,
            "difficulty_choices": Recipe.DIFFICULTY_CHOICES,
            "ingredient_query": ingredient_query,
            "max_time": max_time,
            "recipe_of_day_id": recipe_of_day_id,
            "search_query": search_query,
        },
    )


def recipe_detail(request, slug):
    recipes = Recipe.objects.select_related("category").prefetch_related("ingredient_items", "step_items")
    if not request.user.is_superuser:
        recipes = recipes.filter(is_published=True)

    recipe = get_object_or_404(recipes, slug=slug)
    Recipe.objects.filter(pk=recipe.pk).update(views=recipe.views + 1)
    recipe.views += 1

    ingredients = [item.text for item in recipe.ingredient_items.all()]
    steps = [step.text for step in recipe.step_items.all()]
    is_favorite = False
    comments = recipe.comments.select_related("author").annotate(
        likes_count=Count("reactions", filter=Q(reactions__value=CommentReaction.LIKE)),
        dislikes_count=Count("reactions", filter=Q(reactions__value=CommentReaction.DISLIKE)),
    )
    current_reactions = {}

    if request.user.is_authenticated:
        is_favorite = Favorite.objects.filter(user=request.user, recipe=recipe).exists()
        current_reactions = {
            reaction.comment_id: reaction.value
            for reaction in CommentReaction.objects.filter(comment__recipe=recipe, user=request.user)
        }
    elif request.session.session_key:
        current_reactions = {
            reaction.comment_id: reaction.value
            for reaction in CommentReaction.objects.filter(
                comment__recipe=recipe,
                session_key=request.session.session_key,
            )
        }

    for comment in comments:
        comment.current_reaction = current_reactions.get(comment.pk)

    return render(
        request,
        "recipes/recipe_detail.html",
        {
            "comment_form": CommentForm(),
            "comments": comments,
            "recipe": recipe,
            "ingredients": ingredients,
            "is_favorite": is_favorite,
            "steps": steps,
        },
    )


def categories(request):
    categories = Category.objects.all().order_by("name")
    category_cards = [
        {
            "category": category,
            "recipes": Recipe.objects.filter(category=category, is_published=True).order_by("-created_at")[:4],
            "count": Recipe.objects.filter(category=category, is_published=True).count(),
        }
        for category in categories
    ]

    return render(
        request,
        "recipes/categories.html",
        {
            "category_cards": category_cards,
            "recipes_count": Recipe.objects.filter(is_published=True).count(),
        },
    )


def about(request):
    return render(
        request,
        "recipes/about.html",
        {
            "recipes_count": Recipe.objects.filter(is_published=True).count(),
            "categories_count": Category.objects.count(),
        },
    )


def register(request):
    if request.user.is_authenticated and not request.user.is_superuser:
        return redirect("recipes:home")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            if not request.user.is_authenticated:
                login(request, user)
            return redirect("recipes:home")
    else:
        form = SignUpForm()

    return render(request, "registration/register.html", {"form": form})


@login_required
def toggle_favorite(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug, is_published=True)

    if request.method == "POST":
        favorite, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
        if created:
            messages.success(request, "Рецепт добавлен в избранное.")
        else:
            favorite.delete()
            messages.success(request, "Рецепт удален из избранного.")

    return redirect("recipes:recipe_detail", slug=recipe.slug)


def add_comment(request, slug):
    recipe = get_object_or_404(Recipe, slug=slug, is_published=True)

    if request.method == "POST":
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.recipe = recipe
            if request.user.is_authenticated:
                comment.author = request.user
            comment.save()
            messages.success(request, "Комментарий добавлен.")

    return recipe_comments_redirect(recipe)


def react_comment(request, slug, comment_id, value):
    recipe = get_object_or_404(Recipe, slug=slug, is_published=True)
    comment = get_object_or_404(Comment, pk=comment_id, recipe=recipe)

    if request.method == "POST" and value in {CommentReaction.LIKE, CommentReaction.DISLIKE}:
        if request.user.is_authenticated:
            lookup = {"comment": comment, "user": request.user}
            defaults = {"value": value}
        else:
            if not request.session.session_key:
                request.session.create()
            lookup = {"comment": comment, "session_key": request.session.session_key}
            defaults = {"value": value}

        reaction, created = CommentReaction.objects.get_or_create(defaults=defaults, **lookup)

        if not created and reaction.value == value:
            reaction.delete()
        elif not created:
            reaction.value = value
            reaction.save(update_fields=["value", "updated_at"])

    return recipe_comments_redirect(recipe)


def delete_comment(request, slug, comment_id):
    recipe = get_object_or_404(Recipe, slug=slug, is_published=True)
    comment = get_object_or_404(Comment, pk=comment_id, recipe=recipe)

    if request.method == "POST" and request.user.is_authenticated and request.user.is_superuser:
        if request.POST.get("confirm_delete_comment") == "1":
            comment.delete()
            messages.success(request, "Комментарий удален.")
        else:
            messages.error(request, "Подтвердите удаление комментария.")

    return recipe_comments_redirect(recipe)


@login_required
def profile(request):
    favorites = list(
        Favorite.objects.filter(user=request.user, recipe__is_published=True)
        .select_related("recipe", "recipe__category")
        .order_by("-created_at")
    )
    for favorite in favorites:
        favorite.recipe.card_image_url = recipe_card_image_url(favorite.recipe)

    submitted_recipes = attach_card_images(
        Recipe.objects.filter(author=request.user).select_related("category").order_by("-created_at")
    )

    return render(
        request,
        "recipes/profile.html",
        {
            "favorites": favorites,
            "submitted_recipes": submitted_recipes,
        },
    )


def unique_recipe_slug(title):
    base_slug = slugify(title) or "recipe"
    slug = base_slug
    counter = 2

    while Recipe.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


@login_required
def submit_recipe(request):
    if request.method == "POST":
        form = RecipeSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            recipe = form.save(commit=False)
            recipe.author = request.user
            recipe.slug = unique_recipe_slug(recipe.title)
            recipe.is_published = False
            recipe.save()
            form.save_recipe_parts(recipe)
            messages.success(request, "Рецепт отправлен на проверку администратору.")
            return redirect("recipes:profile")
    else:
        form = RecipeSubmissionForm()

    return render(request, "recipes/submit_recipe.html", {"form": form})
