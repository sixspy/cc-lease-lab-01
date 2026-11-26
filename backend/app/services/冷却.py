"""回收后冷却再申：旁路账册（冷却票）+ 申领核验双轨。

形态择定：冷却截止指纹写入旁路账册（冷却票表），窗内同一租户再申一律拒回。
冷却成败双写两轨：冷却核验表 + 操作留痕；读侧引用不同查询，禁止并查。
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from app.services import 校验, 说明


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def 冷却秒数() -> int:
    规 = 说明.租账规()
    try:
        return max(0, int(str(规.get("冷却秒数", "0")).strip() or "0"))
    except ValueError:
        return 0


def 写下冷却票(conn, 回收行) -> str:
    """回收确认后在旁路账册记下冷却截止指纹，返回票号（秒数<=0 时不落票）。"""
    秒 = 冷却秒数()
    if 秒 <= 0:
        return ""
    现在 = datetime.now(timezone.utc)
    截止 = 现在 + timedelta(seconds=秒)
    票号 = f"cd-{uuid.uuid4().hex[:8]}"
    指纹 = hashlib.sha1(
        f"{回收行['池键']}|{回收行['租户']}|{回收行['回收号']}|{_iso(截止)}".encode("utf-8")
    ).hexdigest()[:12]
    conn.execute(
        """INSERT INTO 冷却票(票号,指纹,池键,租户,回收号,租约号,冷却开始,冷却截止,状态,更新时)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            票号,
            指纹,
            回收行["池键"],
            回收行["租户"],
            回收行["回收号"],
            回收行["租约号"],
            _iso(现在),
            _iso(截止),
            "冷却中",
            _iso(现在),
        ),
    )
    conn.execute(
        "INSERT INTO 操作留痕(时刻,操作,租约号,池键,详情) VALUES (?,?,?,?,?)",
        (校验.此刻(), "写下冷却票", 回收行["租约号"], 回收行["池键"], f"票 {票号} 冷却截止 {_iso(截止)}"),
    )
    return 票号


def _写核验(conn, 池键, 租户, 租约号, 判定, 截止, 详情) -> None:
    """冷却成败双写两轨：冷却核验表一轨，操作留痕一轨。"""
    时刻 = 校验.此刻()
    conn.execute(
        """INSERT INTO 冷却核验(时刻,池键,租户,租约号,判定,冷却截止,详情)
           VALUES (?,?,?,?,?,?,?)""",
        (时刻, 池键, 租户, 租约号, 判定, 截止, 详情),
    )
    conn.execute(
        "INSERT INTO 操作留痕(时刻,操作,租约号,池键,详情) VALUES (?,?,?,?,?)",
        (时刻, 判定, 租约号, 池键, 详情),
    )


def 申领核验(conn, 池键: str, 租户: str, 租约号: str) -> str:
    """申领前核验冷却窗。窗内同一租户抛 ValueError('冷却中已拒')；

    窗已过则懒过期票并放行。两种结局都双写两轨。返回判定文案（无票返回空串）。
    须在调用方的写事务内执行（BEGIN IMMEDIATE 之后），以互斥并发抢申。
    """
    此刻 = 校验.此刻()
    rows = conn.execute(
        "SELECT * FROM 冷却票 WHERE 池键=? AND 租户=? AND 状态='冷却中' ORDER BY 冷却截止 DESC",
        (池键, 租户),
    ).fetchall()
    if not rows:
        return ""
    窗内 = [r for r in rows if r["冷却截止"] > 此刻]
    if 窗内:
        票 = 窗内[0]
        详情 = f"冷却截止 {票['冷却截止']} 前同一租户不得再申（票 {票['票号']}）"
        _写核验(conn, 池键, 租户, 租约号, "冷却中已拒", 票["冷却截止"], 详情)
        raise ValueError(f"冷却中已拒：{详情}")
    for r in rows:
        conn.execute(
            "UPDATE 冷却票 SET 状态='已过期', 更新时=? WHERE 票号=?",
            (此刻, r["票号"]),
        )
    截止 = rows[0]["冷却截止"]
    _写核验(conn, 池键, 租户, 租约号, "冷却已过可申", 截止, f"冷却截止 {截止} 已过，可申领")
    return "冷却已过可申"
