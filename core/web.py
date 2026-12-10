"""Small view helpers shared by every module."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.urls import reverse


def paginate(request, items, per_page=25):
    page = Paginator(items, per_page).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    page.querystring = query.urlencode()
    return page


def cell(value, url=None, badge=None):
    return {"value": "—" if value in (None, "") else value, "url": url, "badge": badge}


def action(label, url_name, *args, post=False, style="outline-primary", confirm="", fields=None):
    return {"label": label, "url": reverse(url_name, args=args), "post": post, "style": style,
            "confirm": confirm, "fields": fields or {}}


def table_page(request, title, headers, page, to_row, **extra):
    """Render a paginated table. `to_row(obj)` returns (cells, actions)."""
    rows = [to_row(obj) for obj in page]
    return render(request, "generic/list.html",
                  {"title": title, "headers": headers, "rows": rows, "page": page,
                   "has_actions": any(actions for _, actions in rows), **extra})


def form_page(request, title, form, success_url, save=None, message="Saved.", note=""):
    """Standard create/edit flow. `save(form)` may raise ValidationError."""
    if request.method == "POST" and form.is_valid():
        try:
            result = save(form) if save else form.save()
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, message)
            return redirect(success_url(result) if callable(success_url) else success_url)
    return render(request, "generic/form.html", {"title": title, "form": form, "note": note})


def run_action(request, func, success):
    """Run a state-changing service call and report the outcome to the user."""
    try:
        func()
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return False
    messages.success(request, success)
    return True
