"""失败测乙：租账互证把冷却影子误标成可申名额（互证服务）。

夹具键：冷却窗内再申。窗内冷却名额不得计入可申名额。
"""
import os
import tempfile
import uuid
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["数据目录"] = _tmp
os.environ["夹具目录"] = str(Path(__file__).resolve().parents[2] / "fixtures")

from app import seed
from app.services import 互证, 回收, 租约, 夹具, 说明


def setup_module():
    seed.初始化库()


def 新场景():
    体 = 夹具.读取("冷却窗内再申")
    说明.改租账规({"冷却秒数": str(体["冷却秒数"])})
    样 = dict(体["租约"][0])
    样["租户"] = f"{样['租户']}-{uuid.uuid4().hex[:6]}"
    样["租约号"] = f"ls-cool-{uuid.uuid4().hex[:8]}"
    首申 = 租约.申领(样)
    单 = 回收.入匣({"租约号": 首申["租约号"], "原因": "到期未续"})
    回收.确认回收(单["回收号"])
    return 样


def test_互证不把冷却影子算作可申名额():
    新场景()
    rep = 互证.跑一次()
    assert "冷却中名额" in rep, "互证明细须含冷却中名额"
    assert "可申名额" in rep, "互证明细须含可申名额"
    assert int(rep["冷却中名额"]) >= 1, "窗内冷却票应计入冷却中名额"
    空余 = sum(
        int(p["容量"]) - int(p["已占"]) for p in 说明.资源池列表() if p["启用"]
    )
    assert int(rep["可申名额"]) == 空余 - int(rep["冷却中名额"]), (
        "冷却影子不得计入可申名额"
    )
