from django.db import models
from blueapps.account.models import User

class WeChatUser(models.Model):
    # 与蓝鲸自带的 User 模型建立一对一关联
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email = models.EmailField(unique=True, null=True)
    motto = models.CharField(max_length=100, null=True, blank=True)
    pic = models.CharField(max_length=50, null=True, blank=True)
    region = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return self.user.username

class Status(models.Model):
    # 关联到我们自定义的 WeChatUser
    user = models.ForeignKey(WeChatUser, on_delete=models.CASCADE)
    text = models.CharField(max_length=280)
    pics = models.CharField(max_length=100, null=True, blank=True)
    pub_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text

    class Meta:
        ordering = ['-id']