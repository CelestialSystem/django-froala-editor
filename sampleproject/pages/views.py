from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PageForm
from .models import Page


@login_required
def new_page(request):
    """The editor outside the admin, with {{ form.media }} in the template."""
    form = PageForm(request.POST or None)
    if form.is_valid():
        return redirect('page', pk=form.save().pk)
    return render(request, 'pages/form.html', {'form': form})


def page(request, pk):
    return render(request, 'pages/page.html', {'page': get_object_or_404(Page, pk=pk)})
