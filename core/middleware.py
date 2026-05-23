# -*- coding: utf-8 -*-
import logging

from django.utils.deprecation import MiddlewareMixin

from home_application.tasks import async_record_api_request

logger = logging.getLogger(__name__)

CMDB_BEHAVIORS = ["biz-list", "set-list", "module-list", "host-list", "host-detail"]

JOB_BEHAVIORS = ["search-file", "backup-file", "backup-file-async", "backup-record"]


class RecordUserBehaviorMiddleware(MiddlewareMixin):
    """
    自定义中间件 - 通过 Celery 异步任务记录用户 API 调用行为

    请求处理流程：
    1. 解析 API 名称和类别
    2. 通过 Celery 异步写入数据库（ApiRequestCount + ApiRequestLog）
    3. 即使记录失败也不影响正常业务请求
    """

    def process_request(self, request):
        try:
            api_name = request.path.split("/")[-1]
            username = request.user.username if request.user.is_authenticated else ""

            if api_name in CMDB_BEHAVIORS:
                api_category = "CMDB"
            elif api_name in JOB_BEHAVIORS:
                api_category = "JOB"
            else:
                api_category = "Unknown"

            # 通过 Celery 异步任务记录 API 请求
            async_record_api_request.delay(api_category, api_name, username)

        except Exception as e:
            logger.exception(f"Unexpected Exception when record user behavior:{e}")

        return None
