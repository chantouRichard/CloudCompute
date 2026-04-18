from django.contrib import admin
from django.urls import path
from moments.views import home, show_user, show_status, submit_post
# 如果需要注销功能可以引入，暂不使用可跳过
# from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('admin/', admin.site.urls),  # Django 后台管理
    path('', home),                   # 首页
    path('user/', show_user),         # 用户信息页
    path('status/', show_status),     # 朋友圈动态页
    path('post/', submit_post),       # 发布动态页
]