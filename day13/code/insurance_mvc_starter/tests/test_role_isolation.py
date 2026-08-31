"""角色数据隔离改造测试：Customer 按上传者过滤 + _to_dict 输出 uploaded_by"""
import pytest
from app.models.customers import Customer


class TestCustomerUploadedBy:
    def test_paginate_filter_by_uploaded_by(self, db):
        # 前置：插入两条不同上传者的客户
        db.add(Customer(id=90001, gender="Male", age=30, driving_license=1,
                        uploaded_by=1, response=0))
        db.add(Customer(id=90002, gender="Female", age=40, driving_license=1,
                        uploaded_by=2, response=1))
        db.commit()
        try:
            data = Customer.paginate(db, 1, 50, {"uploaded_by": 2})
            ids = [c["id"] for c in data["items"]]
            assert 90002 in ids
            assert 90001 not in ids
            assert data["total"] >= 1
            # _to_dict 必须输出 uploaded_by
            item = next(c for c in data["items"] if c["id"] == 90002)
            assert item["uploaded_by"] == 2
        finally:
            db.query(Customer).filter(Customer.id >= 90000).delete()
            db.commit()


from app.services.data_service import get_statistics, get_customers
from app.models.user import User


class TestDataServiceScope:
    def test_statistics_scoped_by_user(self, db):
        db.add(Customer(id=90011, gender="Male", age=30, driving_license=1,
                        uploaded_by=1, response=0))
        db.add(Customer(id=90012, gender="Female", age=40, driving_license=1,
                        uploaded_by=2, response=1))
        db.commit()
        try:
            s2 = get_statistics(db, user_id=2)
            assert s2["total"] >= 1
        finally:
            db.query(Customer).filter(Customer.id >= 90000).delete()
            db.commit()

    def test_customers_with_uploader_username(self, db):
        u = User.find_by_username(db, "admin")
        data = get_customers(db, 1, 50, {"uploaded_by": u.id})
        if data["items"]:
            assert "uploader_username" in data["items"][0]


def _admin_token(client):
    """登录 admin 返回 access_token"""
    r = client.post("/api/v1/auth/login",
                    json={"username": "admin", "password": "admin123"})
    return r.get_json()["data"]["access_token"]


class TestDataApiRoles:
    def test_admin_upload_forbidden(self, client):
        token = _admin_token(client)
        resp = client.post("/api/v1/data/upload",
                           headers={"Authorization": f"Bearer {token}"},
                           data={}, content_type="multipart/form-data")
        assert resp.status_code == 403

    def test_admin_customers_supports_uploaded_by(self, client, db):
        db.add(Customer(id=90021, gender="Male", age=30, driving_license=1,
                        uploaded_by=1, response=0))
        db.commit()
        try:
            token = _admin_token(client)
            resp = client.get("/api/v1/data/customers?uploaded_by=1",
                              headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 200
            body = resp.get_json()
            assert body["code"] == 0
        finally:
            db.query(Customer).filter(Customer.id >= 90000).delete()
            db.commit()

    def test_user_customers_forced_scope(self, client, db):
        # 注册一个普通用户（admin 种子已存在），插入分属不同上传者的数据
        r = client.post("/api/v1/auth/register",
                        json={"username": "role_test_user",
                              "password": "pass123"})
        user_id = r.get_json()["data"]["user"]["id"]
        db.add(Customer(id=90031, gender="Male", age=30, driving_license=1,
                        uploaded_by=user_id, response=0))
        db.add(Customer(id=90032, gender="Female", age=40, driving_license=1,
                        uploaded_by=1, response=1))
        db.commit()
        try:
            token = r.get_json()["data"]["access_token"]
            resp = client.get("/api/v1/data/customers",
                              headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 200
            items = resp.get_json()["data"]["items"]
            ids = [c["id"] for c in items]
            assert 90031 in ids
            assert 90032 not in ids
        finally:
            db.query(Customer).filter(Customer.id >= 90000).delete()
            db.commit()


from app.utils.visualizer import generate_chart, VALID_CHART_TYPES


class TestVisualizerUserScope:
    def test_generate_chart_accepts_user_id(self, db):
        # 签名兼容性：不抛 TypeError 即可
        try:
            generate_chart(db, list(VALID_CHART_TYPES)[0], user_id=None)
        except TypeError:
            pytest.fail("generate_chart 缺少 user_id 参数")
        except Exception:
            # 无数据时空图分支：允许其他业务异常
            pass
