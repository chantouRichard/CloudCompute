# -*- coding: utf-8 -*-
"""
CMDB / JOB / BKVision 模块单元测试

测试覆盖：
- 数据模型（Models）
- API 视图（Views）
- 中间件（Middleware）
- Celery 任务（Tasks）
"""

import json

from blueapps.account import get_user_model
from django.test import RequestFactory, TestCase

from core.middleware import RecordUserBehaviorMiddleware

from . import views
from .models import ApiRequestCount, ApiRequestLog, BackupRecord, BizInfo, HostInfo, ModuleInfo, SetInfo
from .tasks import async_record_api_request

User = get_user_model()

# ==============================
# 1. Model 单元测试
# ==============================


class BizInfoModelTest(TestCase):
    """业务信息模型测试"""

    def test_create_biz(self):
        biz = BizInfo.objects.create(bk_biz_id=1, bk_biz_name="测试业务")
        self.assertEqual(biz.bk_biz_id, 1)
        self.assertEqual(biz.bk_biz_name, "测试业务")

    def test_unique_biz_id(self):
        BizInfo.objects.create(bk_biz_id=1, bk_biz_name="业务A")
        with self.assertRaises(Exception):
            BizInfo.objects.create(bk_biz_id=1, bk_biz_name="业务B")


class SetInfoModelTest(TestCase):
    """集群信息模型测试"""

    def test_create_set(self):
        s = SetInfo.objects.create(bk_set_id=10, bk_set_name="测试集群", bk_biz_id=1)
        self.assertEqual(s.bk_set_id, 10)
        self.assertEqual(s.bk_biz_id, 1)


class ModuleInfoModelTest(TestCase):
    """模块信息模型测试"""

    def test_create_module(self):
        m = ModuleInfo.objects.create(bk_module_id=100, bk_module_name="测试模块", bk_set_id=10, bk_biz_id=1)
        self.assertEqual(m.bk_module_id, 100)
        self.assertEqual(m.bk_set_id, 10)


class HostInfoModelTest(TestCase):
    """主机信息模型测试"""

    def test_create_host(self):
        host = HostInfo.objects.create(
            bk_host_id=1000,
            bk_host_innerip="192.168.1.1",
            operator="admin",
            bk_biz_id=1,
        )
        self.assertEqual(host.bk_host_innerip, "192.168.1.1")

    def test_nullable_fields(self):
        host = HostInfo.objects.create(bk_host_id=1001, bk_host_innerip="10.0.0.1", bk_biz_id=1)
        self.assertIsNone(host.operator)
        self.assertIsNone(host.bk_bak_operator)


class BackupRecordModelTest(TestCase):
    """备份记录模型测试"""

    def test_create_record(self):
        record = BackupRecord.objects.create(
            bk_host_id=1000,
            bk_file_dir="/var/log",
            bk_file_suffix="log",
            bk_backup_name="backup_2025.tar.gz",
            bk_file_create_time="2025-05-23 10:00:00",
            bk_file_operator="admin",
            bk_job_link="https://job.example.com/task/123",
        )
        self.assertEqual(record.bk_host_id, 1000)
        self.assertEqual(record.bk_file_suffix, "log")


class ApiRequestCountModelTest(TestCase):
    """API 请求计数模型测试"""

    def test_create_and_unique(self):
        ApiRequestCount.objects.create(api_category="CMDB", api_name="biz-list", request_count=1)
        with self.assertRaises(Exception):
            ApiRequestCount.objects.create(api_category="CMDB", api_name="biz-list", request_count=1)


class ApiRequestLogModelTest(TestCase):
    """API 请求时序日志模型测试"""

    def test_create_log(self):
        log = ApiRequestLog.objects.create(api_category="CMDB", api_name="biz-list", user="admin")
        self.assertEqual(log.api_category, "CMDB")
        self.assertEqual(log.api_name, "biz-list")
        self.assertEqual(log.user, "admin")
        self.assertIsNotNone(log.request_time)


# ==============================
# 2. View 单元测试
# ==============================


class ViewTestBase(TestCase):
    """View 测试基类"""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(username="testuser", password="testpass")


class CMDBViewsTest(ViewTestBase):
    """CMDB 视图测试"""

    def test_get_bizs_list_requires_auth(self):
        request = self.factory.get("/biz-list/")
        request.user = self.user
        # 测试本地数据库有数据时的返回
        BizInfo.objects.create(bk_biz_id=1, bk_biz_name="测试业务")
        response = views.get_bizs_list(request)
        content = json.loads(response.content)
        self.assertTrue(content["result"])
        self.assertIn("data", content)

    def test_get_sets_list_missing_biz_id(self):
        request = self.factory.get("/set-list/")
        request.user = self.user
        response = views.get_sets_list(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])
        self.assertIn("bk_biz_id", content["message"])

    def test_get_modules_list_missing_params(self):
        request = self.factory.get("/module-list/")
        request.user = self.user
        response = views.get_modules_list(request)
        self.assertIsNotNone(response)

    def test_get_hosts_list_missing_biz_id(self):
        request = self.factory.get("/host-list/")
        request.user = self.user
        response = views.get_hosts_list(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])

    def test_get_host_detail_missing_host_id(self):
        request = self.factory.get("/host-detail/")
        request.user = self.user
        response = views.get_host_detail(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])


class JOBViewsTest(ViewTestBase):
    """JOB 视图测试"""

    def test_search_file_missing_host_list(self):
        request = self.factory.get("/search-file/")
        request.user = self.user
        response = views.search_file(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])

    def test_backup_file_missing_host_list(self):
        request = self.factory.get("/backup-file/")
        request.user = self.user
        response = views.backup_file(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])

    def test_backup_file_async_missing_host_list(self):
        request = self.factory.get("/backup-file-async/")
        request.user = self.user
        response = views.backup_file_async(request)
        content = json.loads(response.content)
        self.assertFalse(content["result"])

    def test_get_backup_record(self):
        request = self.factory.get("/backup-record/")
        request.user = self.user
        response = views.get_backup_record(request)
        content = json.loads(response.content)
        self.assertTrue(content["result"])
        self.assertEqual(content["total"], 0)


# ==============================
# 3. Middleware 单元测试
# ==============================


class MiddlewareTest(TestCase):
    """中间件测试"""

    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = RecordUserBehaviorMiddleware()
        self.user = User.objects.create_user(username="testuser", password="testpass")

    def test_cmdb_behavior_categorization(self):
        request = self.factory.get("/api/biz-list/")
        request.user = self.user
        result = self.middleware.process_request(request)
        self.assertIsNone(result)

    def test_job_behavior_categorization(self):
        request = self.factory.get("/api/search-file/")
        request.user = self.user
        result = self.middleware.process_request(request)
        self.assertIsNone(result)

    def test_unknown_api_does_not_crash(self):
        request = self.factory.get("/api/unknown-endpoint/")
        request.user = self.user
        result = self.middleware.process_request(request)
        self.assertIsNone(result)

    def test_exception_in_middleware_is_silent(self):
        request = self.factory.get("/api/biz-list/")
        request.user = User(username="")  # User without full auth
        result = self.middleware.process_request(request)
        self.assertIsNone(result)


# ==============================
# 4. Celery Task 单元测试
# ==============================


class CeleryTasksTest(TestCase):
    """Celery 异步任务测试"""

    def test_async_record_api_request(self):
        result = async_record_api_request("CMDB", "biz-list", "testuser")
        self.assertIsNone(result)

        # 验证聚合计数
        count = ApiRequestCount.objects.get(api_category="CMDB", api_name="biz-list")
        self.assertEqual(count.request_count, 1)

        # 验证时序日志
        logs = ApiRequestLog.objects.filter(api_category="CMDB", api_name="biz-list")
        self.assertEqual(logs.count(), 1)
        self.assertEqual(logs.first().user, "testuser")

    def test_async_record_api_request_increments_count(self):
        async_record_api_request("CMDB", "biz-list")
        async_record_api_request("CMDB", "biz-list")

        count = ApiRequestCount.objects.get(api_category="CMDB", api_name="biz-list")
        self.assertEqual(count.request_count, 2)
        self.assertEqual(ApiRequestLog.objects.count(), 2)

    def test_async_record_api_request_no_username(self):
        async_record_api_request("JOB", "search-file", "")
        log = ApiRequestLog.objects.first()
        self.assertEqual(log.user, "")
