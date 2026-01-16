from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .services.repoloader import fetch_project_code
from .services.aievaluator import evaluate_project
from .models import Analysis


def landing_view(request):
    if request.method == "POST":
        field = request.POST.get("field")
        github_url = request.POST.get("github_url")
        token = request.POST.get("github_token")

        # 🔒 Token zorunlu
        if not token:
            return render(request, "analysis/landing.html", {
                "error": "GitHub token is required."
            })

        try:
            code_files = fetch_project_code(github_url, token)
        except Exception as e:
            return render(request, "analysis/landing.html", {
                "error": str(e)
            })

        ai = evaluate_project(
            field=field,
            repo_url=github_url,
            code_files=code_files,
        )

        if request.user.is_authenticated:
            Analysis.objects.create(
                user=request.user,
                repo_url=github_url,
                field=field,
                score=ai.get("score", 1),
                summary=" ".join(ai.get("reasons", [])[:2]),
            )

        return render(request, "analysis/dashboard.html", {
            "field": field,
            "github_url": github_url,
            "ai": ai,
            "saved": request.user.is_authenticated,
        })

    return render(request, "analysis/landing.html")


@login_required
def history_view(request):
    analyses = Analysis.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "analysis/history.html", {"analyses": analyses})