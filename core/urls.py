from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = "core"

urlpatterns = [
    path("hello/", views.main, name="hello"),
    path("accounts/signup/", views.signup, name="signup"),
    path(
        "accounts/login/",
        views.login_view,
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("user/", views.user_profile, name="user_profile"),
    # Render the HTML of user profile
    path("user/connections/<int:user_id>", views.public_profile_user_conn, name="user_conn"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path("send-request/<int:res_id>", views.send_request, name="send"),
    path("accept-request/<int:req_id>", views.accept_request, name="accept_req"),
    path("reject-request/<int:req_id>", views.reject_request, name="reject_req"),
    path('user/global-profile/<int:user_id>', views.global_profile, name="global_profile"),
    path('users-discover/', views.discover_profiles, name="dicover"),
    path('--', views.profiles, name="ck"),
    path('user/draft-post/<int:profile_id>/', views.user_post , name="user_post"),
    path('post-like/<int:post_id>/', views.like_post, name="like"),
    path('post-dislike/<int:post_id>/', views.dislike_post, name="dislike"),
]