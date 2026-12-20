from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction
from django.db import IntegrityError
from django.db.models import Q
from django.urls import reverse
from .forms import ProfileEditForm, UserAccountCreationForm
from .models import Profile, ConnectionRequest
from django.core.paginator import Paginator, Page, EmptyPage
from .paginators import Paginators as Pagination
from django.contrib import messages
from django.contrib.auth import authenticate, login
from .models import Post, PostComment
from rest_framework.response import Response
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer, TemplateHTMLRenderer



def login_view(request):

    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(username=username, password=password)
        if user is None:
            messages.error(request, message="Invalid Credentials")
        if user is not None and user.profile.banned != True:
            login(request, user)
            return redirect("core:user_profile")
        
        messages.error(request, message="Your account is banned")
    

    return render(request, "core/login.html")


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


@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer])
@login_required
def user_profile(request):

    profile = get_object_or_404(Profile, user=request.user)
    connections = profile.connections.count()
    excluded_ids = {profile.id}
    excluded_ids.update(profile.connections.values_list("id", flat=True))
    excluded_ids.update(ConnectionRequest.objects.filter(
        sender=profile, status=ConnectionRequest.Status.PENDING
    ).values_list("recipient_id", flat=True))
    excluded_ids.update(ConnectionRequest.objects.filter(
        recipient=profile, status=ConnectionRequest.Status.PENDING
    ).values_list("sender_id", flat=True))
    profiles = Profile.objects.exclude(id__in=excluded_ids)

    page = 1
    paginator = Paginator(profiles, per_page=Pagination.max_limit)
    try :
        profiles = paginator.page(number=page)
    except EmptyPage:
        profiles = []

    requests = ConnectionRequest.objects.filter(
        recipient=profile, status=ConnectionRequest.Status.PENDING
    ).select_related("sender")

    paginator = Paginator(requests, per_page=Pagination.max_limit)
    try:
        requests = paginator.page(number=page)
    except EmptyPage:
        request = []

    login_streak = profile.login_streak
    posts = Post.objects.select_related('by').filter(by=profile)

    paginator = Paginator(posts, per_page=Pagination.max_limit)
    try:
        posts = paginator.page(number=page)
    except EmptyPage:
        posts = []

    if profile.user.is_staff:
        user_avatar = profile.admin_profile
    else:
        user_avatar = profile.avatar_url

    return Response({
        "profile": profile,
        "profiles": profiles,
        "requests": requests,
        "connections": connections,
        "privet": profile.privet,
        "user_avatar": user_avatar,
        "login_streak":login_streak,
        "posts":posts
    },
    template_name= "core/profile.html"
    )

@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer])
@login_required
def global_profile(request, user_id):
    profile = get_object_or_404(Profile, user_id=user_id)
    if profile.user_id == request.user.id:
        return redirect("core:user_profile")

    viewer = request.user.profile
    is_connected = profile.connections.filter(id=viewer.id).exists()
    outgoing_request = ConnectionRequest.objects.filter(
        sender=viewer, recipient=profile, status=ConnectionRequest.Status.PENDING
    ).first()
    incoming_request = ConnectionRequest.objects.filter(
        sender=profile, recipient=viewer, status=ConnectionRequest.Status.PENDING
    ).first()
    posts = Post.objects.select_related('by').filter(by=profile)
    print(posts)

    return Response( {
        "profile": profile,
        "banned":profile.banned,
        "connections": profile.connections.count(),
        "is_connected": is_connected,
        "outgoing_request": outgoing_request,
        "incoming_request": incoming_request,
        "posts":posts,
    },
    template_name="core/public_profile.html"
    )

@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer])
def public_profile_user_conn(request, user_id):
    profile = get_object_or_404(Profile, user=user_id)
    if not request.user.is_authenticated:
        return redirect("core:login")
    if (
        profile.privet
        and profile.user_id != request.user.id
        and not profile.connections.filter(id=request.user.profile.id).exists()
    ):
        return HttpResponseForbidden("This profile's connections are private.")
    connections = profile.connections.all()
    return Response( {"connections": connections}, template_name="core/connection.html")



# def login__view(request):
#     if request.method == "POST"


@login_required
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

    if recipient.banned:
        messages.error(request, message="This account is banned")
        return redirect("core:user_profile")

    try:
        conn_request = ConnectionRequest()


        conn_request.sender=sender
        conn_request.recipient=recipient
        conn_request.save()
        return redirect("core:user_profile")
    except IntegrityError:
        return messages.error(request, message="You are rejected to the user")


# NEED REVERSE URL CORRECTION
def accept_request(request, req_id):
    print(request.user.profile.id, req_id)
    req = ConnectionRequest.objects.get(id=req_id, recipient_id=request.user.profile.id)
    req.accept()
    return redirect(request.META.get("HTTP_REFERER") or "core:user_profile")

def reject_request(request, req_id):
    req = ConnectionRequest.objects.get(id=req_id, recipient_id=request.user.profile.id)
    print(req)
    req.reject()
    return redirect(request.META.get("HTTP_REFERER") or "core:user_profile")


@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer])
def discover_profiles(request):
    query = request.GET.get("q", "").strip()
    profiles = Profile.objects.select_related("user").all().order_by("id")

    if query:
        profiles = profiles.filter(
            Q(name__icontains=query)
            | Q(user__username__icontains=query)
            | Q(role__icontains=query)
            | Q(bio__icontains=query)
        )

    paginator = Paginator(profiles, per_page=Pagination.max_limit)
    profiles_page = paginator.get_page(request.GET.get("page", 1))

    if request.GET.get("format") == "json":
        results = []
        for profile in profiles_page:
            results.append({
                "name": profile.name,
                "username": profile.username,
                "role": profile.get_role_display(),
                "avatar": profile.admin_profile if profile.user.is_staff else profile.avatar_url,
                "url": reverse("core:global_profile", args=[profile.user_id]),
            })
        return JsonResponse({
            "profiles": results,
            "page": profiles_page.number,
            "num_pages": paginator.num_pages,
            "has_previous": profiles_page.has_previous(),
            "has_next": profiles_page.has_next(),
        })

    return Response( {
        "profiles": profiles_page,
        "query": query,
    }, template_name="core/search.html"
    )


def user_post(request, profile_id):

    if request.method == "POST":
        by = Profile.objects.get(id=profile_id)
        message = request.POST.get('message')
        post = Post()
        post.by = by
        post.text = message
        post.save()
        return redirect("core:user_profile")


    return render(request, "core/post.html")

def like_post(request, post_id):
    profile = Profile.objects.get(user_id=request.user.id)
    post = Post.objects.get(id=post_id)

    if profile in post.like_by.all():
        post.like_by.remove(profile)
        post.like = max(post.like - 1, 0)
    else:
        post.like_by.add(profile)
        post.like += 1

    post.save()
    return redirect(request.META.get("HTTP_REFERER") or "core:user_profile")



def dislike_post(request, post_id):
    profile = Profile.objects.get(user_id=request.user.id)
    post = Post.objects.get(id=post_id)

    if profile in post.like_by.all():
        post.like_by.remove(profile)
        post.like = max(post.like - 1, 0)

    else:
        post.dislike += 1

    post.save()
    return redirect(request.META.get("HTTP_REFERER") or "core:user_profile")