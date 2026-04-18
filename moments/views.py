from django.shortcuts import redirect, render
from .models import WeChatUser, Status

# 1. 首页展示
def home(request):
    """
    蓝鲸框架默认开启了登录中间件，
    执行到这里时 request.user 已经是登录后的蓝鲸用户信息了。
    """
    return render(request, 'homepage.html')

# 2. 用户个人信息页
def show_user(request):
    # 通过当前登录用户的 ID 获取对应的 WeChatUser 扩展信息
    user_id = request.user.id
    wechat_user = WeChatUser.objects.get(user_id=user_id)
    return render(request, 'user.html', {'user': wechat_user})

# 3. 朋友圈动态列表
def show_status(request):
    # 获取所有朋友圈动态（模型中已配置按 ID 倒序排列）
    statuses = Status.objects.all()
    return render(request, 'status.html', {'statuses': statuses})

# 4. 发布动态
from config import APP_CODE
from settings import ENVIRONMENT

def submit_post(request):
    user = WeChatUser.objects.get(user=request.user)
    text = request.POST.get('text')
    
    if text:
        status = Status(user=user, text=text)
        status.save()
        
        # 根据环境决定重定向路径
        if ENVIRONMENT == 'dev':
            return redirect('/status/')
        elif ENVIRONMENT == 'stag':
            # 线上环境需要拼接应用特有的前缀
            return redirect(f'/stag--{APP_CODE}/status/')
            
    return render(request, 'my_post.html')