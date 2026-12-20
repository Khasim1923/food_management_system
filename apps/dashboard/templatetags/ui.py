from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag(takes_context=True)
def t(context, en, te):
    return te if context.get("te") else en


@register.simple_tag
def icon(name):
    return format_html(
        '<svg class="ico" aria-hidden="true"><use href="{}#{}"></use></svg>',
        static("images/icons.svg"),
        name,
    )


@register.filter
def mealname(meal, te):
    return (
        ("అల్పాహారం", "మధ్యాహ్న భోజనం", "రాత్రి భోజనం")[meal.slot_id - 1]
        if te
        else meal.kind
    )


@register.filter
def meal_image(slot_id):
    """Build a relative asset path for Django's static tag."""
    return f"images/{slot_id}.svg"
