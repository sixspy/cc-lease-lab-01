"""失败测甲：冷却未结束仍申领成功（回收服务 + 租约服务）。

夹具键：冷却窗内再申。骨签：冷却未结束必须拒再申。
"""
import os
import tempfile
import uuid
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["数据目录"] = _tmp
os.environ["夹具目录"] = str(Path(__file__).resolve().parents[2] / "fixtures")

import pytest

from app import seed
from app.db import 连接
from app.services import 回收, 租约, 夹具, 说明, 校验


def setup_module():
    seed.初始化库()


def 新场景():
    """夹具键：冷却窗内再申。申领→入匣→确认回收，返回(样例, 回收号)。"""
    体 = 夹具.读取("冷却窗内再申")
    说明.改租账规({"冷却秒数": str(体["冷却秒数"])})
    样 = dict(体["租约"][0])
    样["租户"] = f"{样['租户']}-{uuid.uuid4().hex[:6]}"
    样["租约号"] = f"ls-cool-{uuid.uuid4().hex[:8]}"
    首申 = 租约.申领(样)
    单 = 回收.入匣({"租约号": 首申["租约号"], "原因": "到期未续"})
    回收.确认回收(单["回收号"])
    return 样, 单["回收号"]


def test_回收确认写下冷却截止():
    样, 回收号 = 新场景()
    票 = [r for r in 说明.冷却票列表() if r["回收号"] == 回收号]
    assert 票, "回收确认后应在旁路账册写下冷却票"
    assert 票[0]["冷却截止"] > 校验.此刻(), "冷却截止须落在将来"
    assert 票[0]["状态"] == "冷却中"


def test_冷却未结束再申必拒():
    样, _ = 新场景()
    with pytest.raises(ValueError, match="冷却中已拒"):
        租约.申领({"池键": 样["池键"], "租户": 样["租户"], "租期分钟": 30})
    核验 = [r for r in 说明.冷却核验列表() if r["租户"] == 样["租户"]]
    assert any(r["判定"] == "冷却中已拒" for r in 核验), "拒绝须写冷却核验轨"


def test_冷却已过可申():
    样, _ = 新场景()
    conn = 连接()
    conn.execute(
        "UPDATE 冷却票 SET 冷却截止=? WHERE 租户=?",
        ("2000-01-01T00:00:00Z", 样["租户"]),
    )
    conn.commit()
    conn.close()
    ev = 租约.申领({"池键": 样["池键"], "租户": 样["租户"], "租期分钟": 30})
    assert ev["租约号"], "冷却已过应申领成功"
    核验 = [r for r in 说明.冷却核验列表() if r["租户"] == 样["租户"]]
    assert any(r["判定"] == "冷却已过可申" for r in 核验), "放行须写冷却核验轨"
