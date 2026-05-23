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

from . import views

urlpatterns = (
    url(r"biz-list", views.get_bizs_list),
    url(r"set-list", views.get_sets_list),
    url(r"module-list", views.get_modules_list),
    url(r"host-list", views.get_hosts_list),
    url(r"host-detail", views.get_host_detail),
    url(r"backup-record", views.get_backup_record),
    url(r"backup-file-async", views.backup_file_async),  # Celery 异步备份
)
