from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction

from .forms import ProfileEditForm, UserAccountCreationForm
from .models import Profile, ConnectionRequest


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
    
    connections =  profile.connections.all().count()
    profiles = list(Profile.objects.all())
    profiles.remove(profile)
    CN = list(ConnectionRequest.objects.filter(sender_id=profile.id).values_list('recipient_id', flat=True))
    requests_user_sent = list(Profile.objects.filter(id__in=CN))
    print(requests_user_sent)
    
    for reqs in requests_user_sent:
        profiles.remove(reqs)

    

    privet = False

    if profile.privet == True:
        privet = True

    user_avatar = profile.avatar_url
    print(user_avatar)

    requests = ConnectionRequest.objects.filter(recipient=profile, status=ConnectionRequest.Status.PENDING).select_related("sender")
    
    return render(request, "core/profile.html", {"profile": profile, "profiles":profiles, 
                                                 "requests":requests, "connections":connections, 
                                                 "privet":privet, "user_avatar":user_avatar})


def global_profile(request, user_id):

    profile = get_object_or_404(Profile, user=user_id)
        
    connections =  profile.connections.all().count()
    profiles = list(Profile.objects.all())
    profiles.remove(profile)
    CN = list(ConnectionRequest.objects.filter(sender_id=profile.id).values_list('recipient_id', flat=True))
    requests_user_sent = list(Profile.objects.filter(id__in=CN))
    
    for reqs in requests_user_sent:
        profiles.remove(reqs)

    privet = False

    if profile.privet == True:
        privet = True

    user_avatar = profile.avatar_url
    print(user_avatar)

    requests = ConnectionRequest.objects.filter(recipient=profile, status=ConnectionRequest.Status.PENDING).select_related("sender")
    
    return render(request, "core/profile.html", {"profile": profile, "profiles":profiles, 
                                                    "requests":requests, "connections":connections, 
                                                    "privet":privet, "user_avatar":user_avatar})


def public_profile_user_conn(request, user_id):
    profile = get_object_or_404(Profile, user=user_id)
    connections =  profile.connections.all()
    return render(request, "core/connection.html", {"connections":connections})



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



def send_request(request, res_id):
    sender = Profile.objects.get(user_id=request.user.id)
    recipient = Profile.objects.get(user_id=res_id)
    conn_request = ConnectionRequest()

    conn_request.sender=sender
    conn_request.recipient=recipient
    conn_request.save()
    return redirect("core:user_profile")

def accept_request(request, req_id):
    print(request.user.profile.id, req_id)
    req = ConnectionRequest.objects.get(id=req_id, recipient_id=request.user.profile.id)
    req.accept()
    return redirect("core:user_profile")

def reject_request(request, req_id):
    req = ConnectionRequest.objects.get(id=req_id, recipient_id=request.user.profile.id)
    print(req)
    req.reject()
    return redirect("core:user_profile")

def profiles(request):
    # profiles = Profile.objects.filter
    return HttpResponse("Ok")


