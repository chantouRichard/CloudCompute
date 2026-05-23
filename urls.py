# -*- coding: utf-8 -*-
"""
Tencent is pleased to support the open source community by making 蓝鲸智云PaaS平台社区版 (BlueKing PaaS Community
Edition) available.
Copyright (C) 2017-2021 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
"""

from django.conf.urls import url

from home_application import views

urlpatterns = [
    # url(r"^admin/", admin.site.urls),
    # url(r"^account/", include("blueapps.account.urls")),
    # # 如果你习惯使用 Django 模板，请在 home_application 里开发你的应用，
    # # 这里的 home_application 可以改成你想要的名字
    # url(r"^", include("home_application.urls")),
    # # 如果你习惯使用 mako 模板，请在 mako_application 里开发你的应用，
    # # 这里的 mako_application 可以改成你想要的名字
    # url(r"^mako/", include("mako_application.urls")),
    # url(r"^i18n/", include("django.conf.urls.i18n")),
    url(r"^$", views.home),
    url(r"^biz-list/$", views.get_bizs_list),  # 业务列表
    url(r"^set-list/$", views.get_sets_list),  # 集群列表
    url(r"^module-list/$", views.get_modules_list),  # 模块列表
    url(r"^host-list/$", views.get_hosts_list),  # 主机列表
    url(r"^host-detail/$", views.get_host_detail),  # 主机详情
    url(r"^search-file/$", views.search_file),  # 文件查询
    url(r"^backup-file/$", views.backup_file),  # 文件备份
    url(r"^backup-record/$", views.get_backup_record),  # 本地文件备份记录查询
    url(r"^backup-file-async/$", views.backup_file_async),  # Celery 异步文件备份
]
