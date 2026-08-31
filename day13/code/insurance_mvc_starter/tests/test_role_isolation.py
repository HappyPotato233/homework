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
