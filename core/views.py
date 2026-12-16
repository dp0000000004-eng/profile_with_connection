from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction

from .forms import ProfileEditForm, UserAccountCreationForm
from .models import Profile


def main(request):
    return HttpResponse("<h1>Hello, World</h1>")


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:user_profile")

    form = UserAccountCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
        login(request, user)
        return redirect("core:user_profile")

    return render(request, "core/signup.html", {"form": form})


@login_required
def user_profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    profiles = Profile.objects.all()
    return render(request, "core/profile.html", {"profile": profile, "profiles":profiles})


# def login__view(request):
#     if request.method == "POST"


@login_required
@user_passes_test(lambda user: user.is_staff)
def edit_profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    form = ProfileEditForm(request.POST or None, instance=profile)

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("core:user_profile")

    return render(request, "core/edit_profile.html", {"form": form})