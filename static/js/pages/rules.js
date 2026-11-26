let 规缓存 = {};

async function 加载规() {
  规缓存 = await 租约台.getJSON('/api/租账规');
  const box = document.getElementById('规表单');
  box.innerHTML = '<h2>当前规约</h2>';
  for (const [k, v] of Object.entries(规缓存)) {
    const wrap = document.createElement('div');
    wrap.className = '表单行';
    wrap.innerHTML =
      '<div class="项"><label>' + 租约台.安全文本(k) + '</label>' +
      '<input data-key="' + 租约台.安全文本(k) + '" value="' + 租约台.安全文本(v) + '"/></div>';
    box.appendChild(wrap);
  }
}

document.getElementById('保存规').onclick = async () => {
  const msg = document.getElementById('规消息');
  const body = {};
  document.querySelectorAll('#规表单 input[data-key]').forEach((inp) => {
    body[inp.dataset.key] = inp.value;
  });
  try {
    await 租约台.postJSON('/api/租账规', body);
    msg.textContent = '已保存';
    await 加载规();
    await 刷新规冷却();
  } catch (e) {
    msg.textContent = e.message;
  }
};

async function 刷新规冷却() {
  const 票们 = await 租约台.getJSON('/api/冷却票');
  const 此刻 = new Date().toISOString();
  const tb = document.getElementById('规冷却表');
  tb.innerHTML = '';
  for (const t of 票们) {
    if (t.状态 !== '冷却中' || t.冷却截止 <= 此刻) continue;
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(t.票号) + '</td>' +
      '<td>' + 租约台.安全文本(t.池键) + '</td>' +
      '<td>' + 租约台.安全文本(t.租户) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(t.冷却截止)) + '</td>';
    tb.appendChild(tr);
  }
}

加载规();
刷新规冷却();