from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Analysis

@login_required
def history_view(request):
    analyses = Analysis.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "analysis/history.html",
        {"analyses": analyses}
    )