function 冷却票显示状态(r) {
  if (r.状态 === '冷却中' && r.冷却截止 && r.冷却截止 <= new Date().toISOString()) {
    return '已过期';
  }
  return r.状态;
}

async function 刷新回收() {
  const rows = await 租约台.getJSON('/api/回收');
  const 票们 = await 租约台.getJSON('/api/冷却票');
  const 票按回收号 = {};
  for (const t of 票们) 票按回收号[t.回收号] = t;
  const tb = document.getElementById('回收表');
  tb.innerHTML = '';
  for (const r of rows) {
    const tr = document.createElement('tr');
    let ops = '';
    if (r.状态 === '待回收') {
      ops =
        '<button class="按钮 琥珀" data-act="ok" data-id="' + 租约台.安全文本(r.回收号) + '">确认回收</button>' +
        '<button class="按钮 次" data-act="void" data-id="' + 租约台.安全文本(r.回收号) + '">作废</button>';
    }
    const 票 = 票按回收号[r.回收号];
    tr.innerHTML =
      '<td>' + 租约台.安全文本(r.回收号) + '</td>' +
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.原因) + '</td>' +
      '<td>' + 租约台.状态徽章(r.状态) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.入匣时)) + '</td>' +
      '<td>' + 租约台.安全文本(票 ? 租约台.格式化时刻(票.冷却截止) : '—') + '</td>' +
      '<td class="工具条">' + ops + '</td>';
    tb.appendChild(tr);
  }
  tb.querySelectorAll('button').forEach((b) => {
    b.onclick = async () => {
      try {
        if (b.dataset.act === 'ok') {
          await 租约台.postJSON('/api/回收/确认', { 回收号: b.dataset.id });
        } else {
          await 租约台.postJSON('/api/回收/作废', { 回收号: b.dataset.id, 原因: '页面作废' });
        }
        await 刷新回收();
      } catch (e) {
        alert(e.message);
      }
    };
  });
  const 票表 = document.getElementById('冷却票表');
  票表.innerHTML = '';
  for (const t of 票们) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(t.票号) + '</td>' +
      '<td>' + 租约台.安全文本(t.池键) + '</td>' +
      '<td>' + 租约台.安全文本(t.租户) + '</td>' +
      '<td>' + 租约台.安全文本(t.回收号) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(t.冷却截止)) + '</td>' +
      '<td>' + 租约台.状态徽章(冷却票显示状态(t)) + '</td>';
    票表.appendChild(tr);
  }
}

document.getElementById('扫描钮').onclick = async () => {
  const out = await 租约台.postJSON('/api/回收/扫描逾期', {});
  document.getElementById('扫描结果').textContent =
    '处理 ' + (out.处理 ? out.处理.length : 0) + ' 条逾期租约';
  await 刷新回收();
};
document.getElementById('刷新钮').onclick = () => 刷新回收();

刷新回收();
