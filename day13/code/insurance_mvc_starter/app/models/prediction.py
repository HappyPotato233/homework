"""预测记录模型

【MVC 归属】数据层（Model）--定义 predictions 表结构 + 数据操作类方法
【思路】
1. 每次全量预测产生一条记录，含归属用户、模型名、预测条数、数据来源
2. user_id 关联 users.id；员工预测仅见自己的记录，管理员可见全部
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, Session
from app.core.database import Base


class Prediction(Base):
    """预测记录模型"""
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    model_name: Mapped[str] = mapped_column(String(50), nullable=False)
    predicted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, default="customers")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    @classmethod
    def create_record(cls, db: Session, user_id: int, model_name: str,
                      predicted_count: int, source: str = "customers") -> "Prediction":
        """创建一条预测记录并提交"""
        rec = cls(
            user_id=user_id,
            model_name=model_name,
            predicted_count=predicted_count,
            source=source,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec

    @classmethod
    def paginate(cls, db: Session, page: int, per_page: int, user_id: int = None) -> dict:
        """分页查询预测记录，返回 {items, total, page, per_page, pages}

        user_id 非空时仅返回该用户的记录（员工隔离视角）；None=全部（admin）。
        """
        query = db.query(cls)
        if user_id is not None:
            query = query.filter(cls.user_id == user_id)
        total = query.count()
        items = query.order_by(cls.id.desc()).offset((page - 1) * per_page).limit(per_page).all()
        pages = (total + per_page - 1) // per_page if per_page else 0
        return {
            "items": [_to_dict(r) for r in items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
        }


def _to_dict(r: Prediction) -> dict:
    """Prediction 对象转字典（用于 API 响应）"""
    return {
        "id": r.id,
        "user_id": r.user_id,
        "model_name": r.model_name,
        "predicted_count": r.predicted_count,
        "source": r.source,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
