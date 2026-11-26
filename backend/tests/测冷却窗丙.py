"""争用失败测：窗内两单同时抢同一名额各留一行（租约服务冷却锁）。

夹具键：冷却窗内再申。并发双请求顶冷却锁：冷却未结束两单都不得落成，
且每次抢申都须在冷却核验轨各留一行。
"""
import os
import tempfile
import threading
import uuid
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["数据目录"] = _tmp
os.environ["夹具目录"] = str(Path(__file__).resolve().parents[2] / "fixtures")

from app import seed
from app.services import 回收, 租约, 夹具, 说明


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


def test_窗内并发双申不双双落成():
    样 = 新场景()
    结果 = []
    异常 = []

    def 抢():
        try:
            租约.申领({"池键": 样["池键"], "租户": 样["租户"], "租期分钟": 30})
            结果.append("成")
        except ValueError:
            结果.append("拒")
        except Exception as e:  # 数据库锁等异常不允许出现
            异常.append(e)

    线程 = [threading.Thread(target=抢) for _ in range(2)]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join()

    assert not 异常, f"并发申领出现非冷却异常: {异常}"
    assert 结果.count("成") == 0, "冷却未结束两单不得落成"
    在册 = [
        r
        for r in 说明.租约列表()
        if r["租户"] == 样["租户"] and r["状态"] != "已回收"
    ]
    assert len(在册) == 0, "窗内两单各留一行租约即失败"
    核验 = [
        r
        for r in 说明.冷却核验列表()
        if r["租户"] == 样["租户"] and r["判定"] == "冷却中已拒"
    ]
    assert len(核验) >= 2, "两次抢申须在冷却核验轨各留一行"
