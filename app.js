/* ============================================================
   模拟面试 AI 助手 · 原型交互脚本
   ============================================================ */

/* ---------- 数据 ---------- */
const DIMS = [
  { short: '专业深度',   name: '专业深度与岗位匹配度', weight: 30, score: 78, base: 70, color: '--chart-1',
    comment: '技术判断力扎实，React 调优题答到了方法论层面。',
    evidence: '第 7 题 84 分：「先用 Performance 面板定位长任务，再决定优化手段」，思路专业。' },
  { short: '经历真实',   name: '经历真实性与细节支撑', weight: 20, score: 72, base: 72, color: '--chart-2',
    comment: '能讲清机制，但缺少量化结果，STAR 的 R 基本缺失。',
    evidence: '第 3 题全文无数字；被追问后才补出「存成 JSON Schema」这一层。' },
  { short: '逻辑结构',   name: '逻辑结构与表达清晰度', weight: 20, score: 80, base: 74, color: '--chart-3',
    comment: '多数回答有层次，会先定位再展开，是六维里最强的一项。',
    evidence: '第 7 题按「渲染 / 滚动 / 监听」三类成因分点作答，结构清晰。' },
  { short: '沟通表达',   name: '沟通表达与语音表现',   weight: 15, score: 58, base: 70, color: '--chart-4',
    comment: '填充词密集、长停顿较多，明显削弱了内容的说服力。',
    evidence: '00:23 停顿 3.2s；00:41 口头禅密集；全场填充词 34 次，语速波动 231–268 字/分。' },
  { short: '应变抗压',   name: '应变与抗压能力',       weight: 10, score: 75, base: 68, color: '--chart-5',
    comment: '4 次追问中有 3 次补出了新信息，没有重复或卡壳。',
    evidence: '第 3 题被追问后补充了字段映射的具体机制，说明临场能扛住。' },
  { short: '反问质量',   name: '职业素养与反问质量',   weight: 5,  score: 65, base: 70, color: '--chart-6',
    comment: '反问环节只问了团队规模，思考层次偏浅。',
    evidence: 'P5 仅提问 1 个，且为「团队规模多大」这类信息型问题。' }
];

const TREND_LABELS = ['08-05', '08-08', '08-12', '08-17', '08-21', '08-25', '08-28', '08-31'];
const TREND = {
  depth:   [62, 65, 64, 67, 70, 72, 74, 78],
  truth:   [68, 66, 70, 69, 68, 71, 70, 72],
  logic:   [70, 72, 71, 74, 73, 76, 78, 80],
  speech:  [60, 58, 56, 59, 57, 55, 56, 58],
  stress:  [62, 64, 66, 65, 68, 70, 72, 75],
  quality: [55, 58, 60, 62, 61, 63, 64, 65]
};
const TREND_ON = { depth: true, logic: true, speech: true, truth: false, stress: false, quality: false };
const TREND_BASE_LABELS = TREND_LABELS.slice();
const TREND_BASE = JSON.parse(JSON.stringify(TREND));

const PAGE_META = {
  home:       ['工作台',     '首页 / 工作台'],
  resume:     ['简历管理',   '练习 / 简历管理'],
  setup:      ['发起面试',   '练习 / 发起面试'],
  interview:  ['面试进行中', '练习 / 面试进行中'],
  report:     ['评估报告',   '结果 / 评估报告'],
  growth:     ['成长档案',   '结果 / 成长档案'],
  content:    ['内容中心',   '内容 / 题库与面经'],
  membership: ['会员中心',   '账户 / 会员与订单'],
  settings:   ['设置与隐私', '账户 / 设置与隐私'],
  admin:      ['运营后台',   '运营 / 数据看板'],
  login:      ['登录 / 注册', '入口 / 登录注册']
};

/* ---------- 通用工具 ---------- */
/* ---------- 设计令牌 ----------
   图表是 JS 生成的内联 SVG，无法用 CSS 变量自动换色。
   因此图表只持有令牌名（--chart-1 …），渲染时经 tk() 读取当前主题的计算值；
   主题切换后清空缓存并整体重绘，即完成换色。 */
const TOKEN_FALLBACK = {
  '--brand-600': '#1A56DB', '--brand-400': '#93C5FD', '--brand-fill': 'rgba(26,86,219,.16)',
  '--line': '#E5E7EB', '--line-soft': '#F0F2F5', '--ink-700': '#374151', '--ink-500': '#6B7280',
  '--ink-400': '#9CA3AF', '--ink-300': '#D1D5DB', '--surface-1': '#FFFFFF',
  '--chart-track': '#EEF2F7', '--chart-grid-a': '#FAFBFC', '--chart-grid-b': '#FFFFFF',
  '--mask-soft': 'rgba(245,247,250,.72)',
  '--chart-1': '#1A56DB', '--chart-2': '#0F766E', '--chart-3': '#6D28D9',
  '--chart-4': '#B45309', '--chart-5': '#B91C1C', '--chart-6': '#0891B2',
  '--fallback': '#888888'
};
let _tokCache = {};
function tk(name) {
  if (name == null) return name;
  const s = String(name);
  if (s.slice(0, 2) !== '--') return s;          // 已是具体色值则原样返回
  if (s in _tokCache) return _tokCache[s];
  let v = '';
  try {
    v = window.getComputedStyle(document.documentElement).getPropertyValue(s).trim();
  } catch (e) { v = ''; }
  _tokCache[s] = v || TOKEN_FALLBACK[s] || TOKEN_FALLBACK['--fallback'];
  return _tokCache[s];
}
function tkReset() { _tokCache = {}; }

const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.prototype.slice.call(document.querySelectorAll(s));
const SVGNS = 'http://www.w3.org/2000/svg';

function el(tag, attrs, text) {
  const n = document.createElementNS(SVGNS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (text !== undefined) n.textContent = text;
  return n;
}
function clear(svg) { while (svg.firstChild) svg.removeChild(svg.firstChild); }
function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.remove('show'), 2400);
}

/* ---------- 页面导航 ---------- */
function go(page) {
  if (page === 'login') {
    $('#app').style.display = 'none';
    $('#loginView').style.display = 'flex';
    return;
  }
  // 登录门禁：未登录禁止进入任何功能页，一律先登录
  if (!auth) { toast('请先登录'); go('login'); return; }
  // 访问控制：运营后台仅管理员可访问
  if (page === 'admin' && !isAdmin()) { toast('运营后台仅管理员可访问'); return; }
  $('#loginView').style.display = 'none';
  $('#app').style.display = 'flex';
  $$('.nav-item').forEach(n => n.classList.toggle('active', n.dataset.page === page));
  $$('.page').forEach(p => p.classList.remove('active'));
  const target = $('#page-' + page);
  if (target) target.classList.add('active');
  const meta = PAGE_META[page] || ['', ''];
  $('#pageTitle').textContent = meta[0];
  $('#pageCrumb').textContent = meta[1];
  if (page === 'interview') startInterviewClock();
}

/* ============================================================
   登录态与权限
   ------------------------------------------------------------
   账号库为前端演示用的「模拟数据库」，与 database/02_seed_data.sql 一致：
     - 管理员: root / root（super_admin，最高权限，可访问运营后台）
     - 普通用户: 13800000001（free 免费版）/ 13800000002（member 会员）
   生产环境须由后端校验，前端登录态仅作 UI 演示。
   ============================================================ */
const AUTH_KEY = 'ai-interview-auth';
const ACCOUNTS = {
  'root':        { kind: 'admin', username: 'root', password: 'root', role: 'super_admin', label: '超级管理员' },
  '13800000001': { kind: 'user', phone: '13800000001', plan: 'free',   label: '免费版用户' },
  '13800000002': { kind: 'user', phone: '13800000002', plan: 'member', label: '会员用户' }
};
let auth = null;

function loadAuth() {
  try { auth = JSON.parse(localStorage.getItem(AUTH_KEY) || 'null'); } catch (e) { auth = null; }
  return auth;
}
function saveAuth() { try { localStorage.setItem(AUTH_KEY, JSON.stringify(auth)); } catch (e) {} }
function clearAuth() { auth = null; try { localStorage.removeItem(AUTH_KEY); } catch (e) {} }
function isAdmin()  { return !!auth && auth.kind === 'admin'; }
function isMember() { return !!auth && (auth.kind === 'admin' || auth.plan === 'member'); }  // 管理员拥有最高权限

function switchLoginTab(t) {
  $$('#loginTabs .login-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === t));
  const p = $('#loginPhonePanel'); if (p) p.style.display = (t === 'phone') ? '' : 'none';
  const w = $('#loginPwdPanel');   if (w) w.style.display = (t === 'password') ? '' : 'none';
}
function doLoginByPassword() {
  const u = ($('#loginUser').value || '').trim();
  const p = ($('#loginPass').value || '').trim();
  const acc = ACCOUNTS[u];
  if (!acc || acc.kind !== 'admin') { toast('账号不存在或非管理员账号'); return; }
  if (acc.password !== p) { toast('密码错误'); return; }
  auth = { kind: 'admin', username: acc.username, role: acc.role, label: acc.label };
  saveAuth();
  finishLogin('管理员 ' + acc.username + ' 已登录，拥有最高权限');
}
function doLoginByPhone() {
  const phone = ($('#loginPhone').value || '').trim();
  const acc = ACCOUNTS[phone];
  if (!acc || acc.kind !== 'user') { toast('该手机号未注册，演示可用 13800000001 / 13800000002'); return; }
  auth = { kind: 'user', phone: acc.phone, plan: acc.plan, label: acc.label };
  saveAuth();
  finishLogin('欢迎回来，' + acc.label);
}
function finishLogin(msg) {
  applyAccessControl();
  toast(msg);
  go('home');
}
function logout() {
  clearAuth();
  applyAccessControl();
  toast('已退出登录');
  go('login');
}

/* ---------- 访问控制：按登录身份动态显隐 ---------- */
function applyAccessControl() {
  const admin = isAdmin();
  const member = isMember();

  // 1. 运营后台导航：仅管理员可见
  const adminNav = $('#navAdmin');
  if (adminNav) adminNav.style.display = admin ? '' : 'none';

  // 1.1 登录 / 注册页入口：登录后一律隐藏（已登录态不再需要该入口）
  const loginNav = $('#navLogin');
  if (loginNav) loginNav.style.display = auth ? 'none' : '';

  // 1.2 「运营」分组：非管理员时整个分组隐藏（运营后台 + 登录入口均不展示）
  const opsGroup = $('#navOpsGroup');
  if (opsGroup) opsGroup.style.display = admin ? '' : 'none';

  // 2. 会员限制点动态化
  applyMemberFeatures(member);

  // 3. 简历份数上限
  updateResumeCount();

  // 4. 侧栏身份标识
  renderUserBadge();
}

function applyMemberFeatures(member) {
  // 简历诊断：完整版遮罩 + 标题标签
  const diagMask = $('#diagLocked');
  if (diagMask) {
    const overlay = diagMask.querySelector('.lm-overlay');
    if (overlay) overlay.style.display = member ? 'none' : '';
  }
  const diagLabel = $('#diagLabel');
  if (diagLabel) diagLabel.textContent = member ? '完整版' : '简版（免费版）';

  // 人设 / 音色 会员锁定卡（data-membership 标记）
  $$('[data-membership]').forEach(el => {
    const group = el.getAttribute('data-membership');
    if (member) {
      el.classList.remove('disabled');
      el.setAttribute('onclick', "pickOne(this, '" + group + "')");
      const lock = el.querySelector('.oc-lock');
      if (lock) lock.style.display = 'none';
      if (!el.querySelector('.oc-check')) {
        const c = document.createElement('div'); c.className = 'oc-check'; c.textContent = '✓'; el.appendChild(c);
      }
    } else {
      el.classList.add('disabled');
      el.removeAttribute('onclick');
      const lock = el.querySelector('.oc-lock');
      if (lock) lock.style.display = '';
      const c = el.querySelector('.oc-check');
      if (c) c.remove();
    }
  });

  // 成长档案：近5场提示 + 历史「会员可见」行
  const trendNotice = $('#trendNotice');
  if (trendNotice) trendNotice.style.display = member ? 'none' : '';
  const lockedRow = $('#historyLockedRow');
  if (lockedRow) {
    lockedRow.style.opacity = member ? '1' : '.45';
    const badge = lockedRow.querySelector('.badge');
    if (badge) badge.textContent = member ? '可查看' : '会员可见';
  }

  // 额度显示（侧栏 + 发起面试页）
  updateQuota(member);

  // 趋势图遮罩按 isMember() 判断，此处重绘一次
  if (typeof trendChart === 'function') trendChart();
}

function updateQuota(member) {
  const planTag = $('#quotaPlanTag'); if (planTag) planTag.textContent = member ? '会员' : '免费版';
  const quotaNum = $('#quotaNum');     if (quotaNum) quotaNum.innerHTML = member ? '不限' : '1<small> / 3 次</small>';
  const quotaBar = $('#quotaBar');     if (quotaBar) quotaBar.style.width = member ? '100%' : '33%';
  const upBtn = $('#quotaUpgradeBtn'); if (upBtn) upBtn.style.display = member ? 'none' : '';

  const qb = $('#quotaBadge');  if (qb) qb.textContent = member ? '不限次' : '剩余 1 次';
  const qBig = $('#quotaBig');  if (qBig) qBig.innerHTML = member ? '不限' : '1<small style="font-size:13px;color:var(--ink-400);font-weight:500"> / 3 次免费额度</small>';
  const qBar2 = $('#quotaBar2'); if (qBar2) qBar2.style.width = member ? '100%' : '33%';
  const qHint = $('#quotaHint'); if (qHint) qHint.innerHTML = member ? '会员不限次，尽情练习' : '本次将消耗 1 次额度。会员不限次，<a href="javascript:go(\'membership\')">查看套餐</a>';
}

function renderUserBadge() {
  const el = $('#userBadge');
  if (!el) return;
  if (!auth) { el.style.display = 'none'; return; }
  el.style.display = 'flex';
  const badge = isAdmin()
    ? '<span class="badge badge-solid-brand">' + auth.label + '</span>'
    : '<span class="badge ' + (isMember() ? 'badge-ok' : '') + '">' + auth.label + '</span>';
  el.innerHTML = badge + '<button class="btn btn-sm" onclick="logout()">退出</button>';
}

$$('.nav-item').forEach(n => n.addEventListener('click', () => go(n.dataset.page)));

/* ---------- Tab ---------- */
function bindTabs(containerId) {
  const c = $('#' + containerId);
  if (!c) return;
  c.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
      c.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      const panel = document.getElementById(tab.dataset.tab);
      if (!panel) return;
      panel.parentNode.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      panel.classList.add('active');
    });
  });
}
bindTabs('reportTabs');
bindTabs('contentTabs');

/* ---------- 雷达图 ---------- */
function radar(svgId, dims, values, benchmark, opts) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  clear(svg);
  const W = svg.viewBox.baseVal.width, H = svg.viewBox.baseVal.height;
  const cx = W / 2, cy = H / 2 + (opts && opts.cyOffset || 0);
  const r = opts && opts.r ? opts.r : Math.min(W, H) / 2 - 46;
  const n = dims.length;
  const ang = (i) => (-Math.PI / 2) + (i * 2 * Math.PI / n);
  const pt = (i, v) => [cx + Math.cos(ang(i)) * r * (v / 100), cy + Math.sin(ang(i)) * r * (v / 100)];

  // 网格
  for (let lv = 1; lv <= 4; lv++) {
    const pts = [];
    for (let i = 0; i < n; i++) { const p = pt(i, lv * 25); pts.push(p[0] + ',' + p[1]); }
    svg.appendChild(el('polygon', { points: pts.join(' '), fill: lv % 2 ? tk('--chart-grid-a') : tk('--chart-grid-b'), stroke: tk('--line'), 'stroke-width': 1 }));
  }
  // 轴线
  for (let i = 0; i < n; i++) {
    const p = pt(i, 100);
    svg.appendChild(el('line', { x1: cx, y1: cy, x2: p[0], y2: p[1], stroke: tk('--line'), 'stroke-width': 1 }));
  }
  // 基准线
  if (benchmark) {
    const pts = benchmark.map((v, i) => pt(i, v).join(','));
    svg.appendChild(el('polygon', { points: pts.join(' '), fill: 'none', stroke: tk('--ink-400'), 'stroke-width': 1.4, 'stroke-dasharray': '4 3' }));
  }
  // 数据区
  const dpts = values.map((v, i) => pt(i, v).join(','));
  svg.appendChild(el('polygon', { points: dpts.join(' '), fill: tk('--brand-fill'), stroke: tk('--brand-600'), 'stroke-width': 2, 'stroke-linejoin': 'round' }));
  values.forEach((v, i) => {
    const p = pt(i, v);
    svg.appendChild(el('circle', { cx: p[0], cy: p[1], r: 3.4, fill: tk('--surface-1'), stroke: tk('--brand-600'), 'stroke-width': 2 }));
  });
  // 标签
  dims.forEach((d, i) => {
    const p = pt(i, 124);
    const anchor = Math.abs(p[0] - cx) < 12 ? 'middle' : (p[0] > cx ? 'start' : 'end');
    svg.appendChild(el('text', {
      x: p[0], y: p[1] + 4, 'text-anchor': anchor,
      'font-size': opts && opts.fontSize || 11.5, fill: tk('--ink-700'), 'font-weight': 500
    }, d.short));
    if (opts && opts.showScore) {
      svg.appendChild(el('text', {
        x: p[0], y: p[1] + 18, 'text-anchor': anchor,
        'font-size': 11, fill: tk('--ink-500')
      }, values[i]));
    }
  });
}

/* ---------- 环形进度 ---------- */
function ring(svgId, percent) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  clear(svg);
  const cx = 66, cy = 66, r = 54, sw = 12;
  const C = 2 * Math.PI * r;
  svg.appendChild(el('circle', { cx, cy, r, fill: 'none', stroke: tk('--chart-track'), 'stroke-width': sw }));
  const arc = el('circle', {
    cx, cy, r, fill: 'none', stroke: tk('--brand-600'), 'stroke-width': sw,
    'stroke-linecap': 'round', 'stroke-dasharray': C,
    'stroke-dashoffset': C, transform: 'rotate(-90 66 66)'
  });
  svg.appendChild(arc);
  let cur = C;
  const target = C * (1 - percent / 100);
  arc.setAttribute('stroke-dashoffset', C);
  const step = () => {
    cur += (target - cur) * 0.12;
    arc.setAttribute('stroke-dashoffset', cur);
    if (Math.abs(target - cur) > 0.4) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* ---------- 折线趋势图 ---------- */
function trendChart() {
  const svg = $('#trendChart');
  if (!svg) return;
  clear(svg);
  const W = 900, H = 320, L = 46, R = 18, T = 16, B = 40;
  const n = TREND_LABELS.length;
  const x = (i) => L + (W - L - R) * (i / (n - 1));
  const y = (v) => T + (H - T - B) * (1 - (v - 40) / 60);

  // 网格与 Y 轴
  for (let v = 40; v <= 100; v += 15) {
    svg.appendChild(el('line', { x1: L, y1: y(v), x2: W - R, y2: y(v), stroke: tk('--line-soft'), 'stroke-width': 1 }));
    svg.appendChild(el('text', { x: L - 10, y: y(v) + 4, 'text-anchor': 'end', 'font-size': 11, fill: tk('--ink-400') }, v));
  }
  // 基准线 70
  svg.appendChild(el('line', { x1: L, y1: y(70), x2: W - R, y2: y(70), stroke: tk('--ink-300'), 'stroke-width': 1, 'stroke-dasharray': '5 4' }));
  svg.appendChild(el('text', { x: W - R, y: y(70) - 6, 'text-anchor': 'end', 'font-size': 10.5, fill: tk('--ink-400') }, '基准线 70'));

  // X 轴标签
  TREND_LABELS.forEach((lb, i) => {
    svg.appendChild(el('text', { x: x(i), y: H - 14, 'text-anchor': 'middle', 'font-size': 11, fill: tk('--ink-400') }, lb));
  });

  // 会员可见区遮罩（近 5 场之前）；会员/管理员可见全量，不再遮罩
  const cut = n - 5;
  if (TREND_ON_ANY() && cut > 0 && !isMember()) {
    svg.appendChild(el('rect', { x: L, y: T, width: x(cut) - L, height: H - T - B, fill: tk('--mask-soft') }));
    svg.appendChild(el('line', { x1: x(cut), y1: T, x2: x(cut), y2: H - B, stroke: tk('--ink-300'), 'stroke-dasharray': '4 3' }));
    svg.appendChild(el('text', { x: x(cut) + 8, y: T + 14, 'font-size': 10.5, fill: tk('--ink-400') }, '← 更早场次为会员可见'));
  }

  DIMS.forEach((d) => {
    const key = d.code;
    if (!TREND_ON[key]) return;
    const pts = TREND[key].map((v, i) => x(i) + ',' + y(v)).join(' ');
    svg.appendChild(el('polyline', { points: pts, fill: 'none', stroke: tk(d.color), 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
    TREND[key].forEach((v, i) => {
      svg.appendChild(el('circle', { cx: x(i), cy: y(v), r: 3.2, fill: tk('--surface-1'), stroke: tk(d.color), 'stroke-width': 2 }));
    });
    const last = TREND[key][n - 1];
    svg.appendChild(el('text', { x: x(n - 1) + 8, y: y(last) + 4, 'font-size': 11, fill: tk(d.color), 'font-weight': 600 }, d.short + ' ' + last));
  });
}
DIMS.forEach((d, i) => { d.code = ['depth', 'truth', 'logic', 'speech', 'stress', 'quality'][i]; });
const TREND_ON_ANY = () => Object.keys(TREND_ON).some(k => TREND_ON[k]);

function renderLegend() {
  const box = $('#trendLegend');
  if (!box) return;
  box.innerHTML = '';
  DIMS.forEach((d) => {
    const item = document.createElement('div');
    item.className = 'legend-item' + (TREND_ON[d.code] ? '' : ' off');
    item.innerHTML = '<i style="background:' + tk(d.color) + '"></i>' + d.name;
    item.addEventListener('click', () => {
      TREND_ON[d.code] = !TREND_ON[d.code];
      item.classList.toggle('off', !TREND_ON[d.code]);
      trendChart();
    });
    box.appendChild(item);
  });
}

/* ---------- 柱状图 / 迷你图 ---------- */
function barChart(svgId, data, labels) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  clear(svg);
  const W = 620, H = 220, L = 40, R = 10, T = 14, B = 28;
  const max = Math.max.apply(null, data) * 1.15;
  const bw = (W - L - R) / data.length;
  data.forEach((v, i) => {
    const h = (H - T - B) * (v / max);
    const x = L + i * bw + bw * 0.18;
    const w = bw * 0.64;
    svg.appendChild(el('rect', { x, y: H - B - h, width: w, height: h, rx: 3, fill: i === data.length - 1 ? tk('--brand-600') : tk('--brand-400') }));
    if (i % 2 === 0 || i === data.length - 1) {
      svg.appendChild(el('text', { x: x + w / 2, y: H - 10, 'text-anchor': 'middle', 'font-size': 10, fill: tk('--ink-400') }, labels[i]));
    }
  });
  for (let k = 0; k <= 4; k++) {
    const v = Math.round(max * k / 4);
    const yy = H - B - (H - T - B) * (v / max);
    svg.appendChild(el('line', { x1: L, y1: yy, x2: W - R, y2: yy, stroke: tk('--line-soft') }));
    svg.appendChild(el('text', { x: L - 8, y: yy + 4, 'text-anchor': 'end', 'font-size': 10, fill: tk('--ink-400') }, v));
  }
}
function spark(svgId, data, color) {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  clear(svg);
  const W = 200, H = 30;
  const max = Math.max.apply(null, data), min = Math.min.apply(null, data);
  const pts = data.map((v, i) => (i * (W / (data.length - 1))) + ',' + (H - 3 - (H - 8) * ((v - min) / (max - min || 1)))).join(' ');
  svg.appendChild(el('polyline', { points: pts, fill: 'none', stroke: tk(color), 'stroke-width': 1.6, 'stroke-linejoin': 'round' }));
}

/* ---------- 报告页维度列表 ---------- */
function renderDimList() {
  const box = $('#dimList');
  if (!box) return;
  box.innerHTML = DIMS.map((d) => {
    const cls = d.score >= 75 ? 'ok' : (d.score >= 65 ? '' : 'danger');
    const diff = d.score - d.base;
    const diffTxt = diff >= 0 ? '<span style="color:var(--danger-600)">高于基准 ' + diff + '</span>'
                              : '<span style="color:var(--ok-600)">低于基准 ' + (-diff) + '</span>';
    return '<div class="dim-row">' +
      '<div class="dim-name">' + d.name + '</div>' +
      '<div class="dim-weight">' + d.weight + '%</div>' +
      '<div class="dim-bar"><div class="bar ' + cls + '"><i style="width:' + d.score + '%"></i></div>' +
        '<div class="dim-comment">' + d.comment + ' <span class="t-xs dim">' + diffTxt + '</span></div>' +
        '<div class="evidence">' + d.evidence + '</div></div>' +
      '<div class="dim-score">' + d.score + '</div>' +
    '</div>';
  }).join('');
}

/* ---------- 练习日历 ---------- */
function renderCalendar() {
  const box = $('#calendar');
  if (!box) return;
  const seed = [0,1,0,0,2,0,1, 0,0,1,3,0,0,1, 1,0,2,0,1,0,0, 0,1,0,0,2,1,0, 3,0,1,0,0,1, 2,0,0,1,3,0,0, 1,2,0,1,0,0,1, 0,1,0,3,0,2,0, 1,0,0,1,2,0,1, 0,2,1,0,0,3,1, 1,0,0,2,0,1,3, 0,1,2,0,1,0,0, 3,1,0,0,2,1,0];
  box.innerHTML = seed.map(v => '<span class="cal-cell ' + (v === 0 ? '' : 'l' + v) + '"></span>').join('');
}

/* ---------- 交互：配置页选择 ---------- */
function pickOne(node, group) {
  const parent = node.parentNode;
  parent.querySelectorAll('.opt-card').forEach(c => c.classList.remove('active'));
  node.classList.add('active');
}
function selectResume(node) {
  const wasActive = node.classList.contains('active');
  $$('.resume-file').forEach(n => n.classList.remove('active'));
  if (!wasActive) {
    node.classList.add('active');
    const t = node.querySelector('.rf-title');
    toast('已选择简历：' + (t ? t.textContent : ''));
  } else {
    toast('已取消选中简历');
  }
}
function pickPlan(node) {
  $$('.plan-card').forEach(n => n.classList.remove('featured'));
  node.classList.add('featured');
  toast('已选择：' + node.querySelector('.pc-name').textContent + '（演示原型，未唤起支付）');
}
function togglePlay(btn) {
  btn.textContent = btn.textContent === '▶' ? '❚❚' : '▶';
}

/* ---------- 简历：上传与选中 ---------- */
let resumeCount = 1;                       // 初始已有 1 份（李明-前端工程师-3年.pdf）
function resumeLimit() { return isMember() ? Infinity : 2; }   // 免费版 2 份，会员不限

function openResumeUpload() {
  if (resumeCount >= resumeLimit()) { toast('免费版仅可保存 2 份简历，升级会员解锁更多'); return; }
  const input = $('#resumeFileInput');
  if (!input) { toast('当前环境无法打开文件选择框'); return; }
  input.click();
}
function onResumeFileChange(e) {
  const files = Array.prototype.slice.call((e.target && e.target.files) || []);
  if (!files.length) return;
  let added = 0;
  files.forEach(f => {
    if (resumeCount >= resumeLimit()) { toast('已达免费版 2 份上限，升级会员解锁更多'); return; }
    if (f.size > 10 * 1024 * 1024) { toast('「' + f.name + '」超过 10MB，已跳过'); return; }
    addResume(f.name);
    resumeCount++;
    added++;
  });
  if (added) { updateResumeCount(); toast('已上传 ' + added + ' 份简历（解析中…）'); }
  e.target.value = '';                     // 允许再次选择同一文件
}
function addResume(name) {
  const ext = (name.split('.').pop() || 'PDF').toUpperCase();
  // 1) 简历管理页：在「上传新简历」区块前插入一张简历卡
  const zone = $('.upload-zone');
  if (zone) {
    const el = document.createElement('div');
    el.className = 'resume-file';
    el.innerHTML = '<div class="rf-ic">' + ext + '</div>' +
      '<div class="rf-main"><div class="rf-title">' + name + '</div><div class="rf-sub">刚刚上传 · 解析中…</div></div>' +
      '<span class="badge badge-warn">解析中</span>';
    el.onclick = function () { selectResume(this); };
    zone.parentNode.insertBefore(el, zone);
  }
  // 2) 发起面试页：把「空位」卡变成真实简历卡
  const slot = $('#resumeSlot');
  if (slot) {
    slot.className = 'opt-card';
    slot.innerHTML = '<div class="oc-title">' + name + '</div>' +
      '<div class="oc-desc">刚刚上传 · 解析中…</div><div class="oc-check">✓</div>';
    slot.setAttribute('onclick', "pickOne(this, 'resume')");
  }
}
function updateResumeCount() {
  const el = $('#resumeCountLabel');
  if (!el) return;
  el.textContent = isMember() ? (resumeCount + ' 份（会员不限）') : (resumeCount + ' / 2 份（免费版）');
}

/* ---------- 目标岗位：数据驱动渲染 + 新建 ---------- */
const JOBS = [
  { name: '前端工程师', company: '字节跳动', status: 'JD 已解析 · 提取技能要求 8 项', isDefault: true },
  { name: '前端开发', company: '腾讯', status: 'JD 已解析 · 提取技能要求 6 项', isDefault: false }
];
function jobTitle(j) { return j.name + (j.company ? ' · ' + j.company : ''); }
function renderJobList() {
  const box = $('#resumeJobList');
  if (!box) return;
  box.innerHTML = JOBS.map(j =>
    '<div class="list-item">' +
      '<div class="li-main"><div class="li-title">' + jobTitle(j) + '</div><div class="li-sub">' + j.status + '</div></div>' +
      (j.isDefault ? '<span class="badge badge-brand">默认</span>' : '') +
    '</div>').join('');
}
function renderJobOpts() {
  const box = $('#setupJobOpts');
  if (!box) return;
  box.innerHTML = JOBS.map(j =>
    '<div class="opt-card' + (j.isDefault ? ' active' : '') + '" onclick="pickOne(this, \'job\')">' +
      '<div class="oc-title">' + jobTitle(j) + (j.isDefault ? ' <span class="badge badge-brand">默认</span>' : '') + '</div>' +
      '<div class="oc-desc">' + j.status + '</div>' +
      '<div class="oc-check">✓</div>' +
    '</div>').join('');
}
function renderJobs() { renderJobList(); renderJobOpts(); }

function openNewJobModal() {
  const m = $('#newJobModal');
  if (!m) { toast('当前环境无法打开新建岗位弹窗'); return; }
  $('#njName').value = '';
  $('#njCompany').value = '';
  $('#njJd').value = '';
  $('#njDefault').checked = false;
  m.classList.add('show');
}
function closeNewJobModal() { const m = $('#newJobModal'); if (m) m.classList.remove('show'); }
function submitNewJob() {
  const name = ($('#njName').value || '').trim();
  const company = ($('#njCompany').value || '').trim();
  const jd = ($('#njJd').value || '').trim();
  if (!name) { toast('请填写岗位名称'); return; }
  if (!jd) { toast('请粘贴 JD 内容'); return; }
  const isDefault = $('#njDefault').checked;
  const skills = Math.max(3, Math.min(12, Math.round(jd.length / 15)));   // 演示：按 JD 长度伪造技能项数
  const job = { name: name, company: company, status: 'JD 待解析 · 提取技能要求 ' + skills + ' 项', isDefault: isDefault };
  if (isDefault) JOBS.forEach(j => { j.isDefault = false; });
  JOBS.push(job);
  renderJobs();
  closeNewJobModal();
  toast('已新建岗位「' + name + '」' + (isDefault ? '，并设为默认' : ''));
}

/* ---------- 弹窗 ---------- */
function openDeleteModal() { $('#deleteModal').classList.add('show'); }
function closeModal() { $('#deleteModal').classList.remove('show'); }
$('#deleteModal').addEventListener('click', (e) => { if (e.target.id === 'deleteModal') closeModal(); });
$('#newJobModal').addEventListener('click', (e) => { if (e.target.id === 'newJobModal') closeNewJobModal(); });

/* ============================================================
   语音引擎 · Web Speech API
   ------------------------------------------------------------
   TTS 需绕开两个已知坑：
     1) Chrome 连续播报 ~15s 后会静默卡死 → 按句切分 + pause/resume 心跳保活
     2) cancel() 同样会触发 onend/onerror → 用 gen 令牌作废在途回调
   ASR 需绕开：
     1) continuous=true 时仍会在静音后自动 onend → 受控自动重启
     2) 面试官的播报会被识别成你的答案 → 与 TTS 严格互斥 + 切换缓冲
   ============================================================ */

/* ---------- TTS：面试官播报 ---------- */
const TTS = {
  supported: (typeof window !== 'undefined') && ('speechSynthesis' in window) && ('SpeechSynthesisUtterance' in window),
  voice: null,
  rate: 1.0,
  gen: 0,
  speaking: false,
  keepAlive: null,
  _cb: {},

  init() {
    if (!this.supported) return;
    const pick = () => {
      const vs = window.speechSynthesis.getVoices() || [];
      if (!vs.length) return;
      const zh = vs.filter(v => /^zh/i.test(v.lang || ''));
      const prefer = ['Xiaoxiao', 'Yaoyao', 'Huihui', 'Tingting', 'Google 普通话', 'Chinese'];
      this.voice =
        zh.filter(v => v.localService).find(v => prefer.some(p => (v.name || '').indexOf(p) >= 0)) ||
        zh.find(v => v.localService) ||
        zh[0] || null;
      ivRenderVoiceBadge();
    };
    pick();
    window.speechSynthesis.onvoiceschanged = pick;
  },

  /* 长句切分：单句超过 80 字也会触发 Chrome 的静默卡死 */
  chunk(text) {
    const t = String(text || '').replace(/\s+/g, ' ').trim();
    if (!t) return [];
    const sents = t.match(/[^。！？；!?;]+[。！？；!?;]?/g) || [t];
    const out = [];
    sents.forEach(s => {
      s = s.trim();
      if (!s) return;
      if (s.length <= 80) { out.push(s); return; }
      for (let i = 0; i < s.length; i += 80) out.push(s.slice(i, i + 80));
    });
    return out;
  },

  speak(text, cb) {
    this.stop();
    const gen = ++this.gen;
    this._cb = cb || {};
    const parts = this.chunk(text);
    if (!this.supported || !parts.length) { this._cb.onUnavailable && this._cb.onUnavailable(); return; }

    let i = 0;
    const finish = () => {
      if (gen !== this.gen) return;   // 已被 stop() 或新一次播报接管
      this.gen++;
      this._stopKeepAlive();
      this.speaking = false;
      this._cb.onEnd && this._cb.onEnd();
    };
    const next = () => {
      if (gen !== this.gen) return;
      if (i >= parts.length) { finish(); return; }
      let u;
      try { u = new SpeechSynthesisUtterance(parts[i]); } catch (e) { finish(); return; }
      if (this.voice) { u.voice = this.voice; u.lang = this.voice.lang; } else { u.lang = 'zh-CN'; }
      u.rate = this.rate; u.pitch = 1; u.volume = 1;
      u.onstart = () => {
        if (gen !== this.gen || this.speaking) return;
        this.speaking = true;
        this._cb.onStart && this._cb.onStart();
      };
      u.onend = () => { i++; next(); };
      u.onerror = (e) => {
        const err = (e && e.error) || '';
        if (err === 'interrupted' || err === 'canceled') return;  // 由 stop() 统一收尾
        i++; next();                                              // 单句失败则跳过，不让整段卡住
      };
      try { window.speechSynthesis.speak(u); } catch (e) { finish(); return; }
      this._startKeepAlive();
    };
    next();
  },

  /* 心跳保活：Chrome 长语音静默卡死的经典解法 */
  _startKeepAlive() {
    this._stopKeepAlive();
    this.keepAlive = setInterval(() => {
      if (!this.speaking) return;
      try { window.speechSynthesis.pause(); window.speechSynthesis.resume(); } catch (e) { /* 忽略 */ }
    }, 9000);
  },
  _stopKeepAlive() {
    if (this.keepAlive) { clearInterval(this.keepAlive); this.keepAlive = null; }
  },

  stop() {
    this.gen++;                       // 让所有在途回调失效
    this._stopKeepAlive();
    this.speaking = false;
    try { window.speechSynthesis.cancel(); } catch (e) { /* 忽略 */ }
  },

  /* 浏览器要求用户激活后才允许出声，借首次点击预热 */
  warmup() {
    if (!this.supported) return;
    try {
      const u = new SpeechSynthesisUtterance(' ');
      u.volume = 0;
      window.speechSynthesis.speak(u);
      window.speechSynthesis.cancel();
    } catch (e) { /* 忽略 */ }
  }
};

/* ---------- ASR：用户作答识别 ---------- */
const ASR = {
  R: (typeof window !== 'undefined') ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null,
  supported: (typeof window !== 'undefined') && !!(window.SpeechRecognition || window.webkitSpeechRecognition),
  rec: null,
  listening: false,
  finalText: '',
  cb: {},
  silenceTimer: null,
  hardTimer: null,
  restarts: 0,
  SILENCE_MS: 2600,     // 仅作「已停顿」轻提示的计时基准；不再因静音自动结束作答（用户必须手动「确认回答完毕」）
  MAX_MS: 180000,       // 单次最长 3 分钟

  start(cb) {
    this.stop();
    this.cb = cb || {};
    if (!this.supported || !this.R) { this.cb.onUnavailable && this.cb.onUnavailable(); return; }
    this.finalText = '';
    this.restarts = 0;
    this.listening = true;
    this._boot();
  },

  _boot() {
    if (!this.listening) return;
    let r;
    try { r = new this.R(); } catch (e) { this._fail('start-failed'); return; }
    r.lang = 'zh-CN';
    r.continuous = true;
    r.interimResults = true;
    r.maxAlternatives = 1;

    r.onresult = (e) => {
      if (!this.listening) return;
      let interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const res = e.results[i];
        const t = (res[0] && res[0].transcript) || '';
        if (res.isFinal) this.finalText += t; else interim += t;
      }
      this.cb.onResult && this.cb.onResult(this.finalText, interim);
      this._armSilence();
    };

    r.onerror = (e) => {
      const err = (e && e.error) || 'unknown';
      if (err === 'no-speech') { this._armSilence(); return; }   // 只是没出声，不算失败
      if (err === 'aborted') return;                             // 主动停止
      this.listening = false;
      this._clearTimers();
      try { r.stop(); } catch (x) { /* 忽略 */ }
      this.cb.onError && this.cb.onError(err);
    };

    r.onend = () => {
      if (!this.listening) return;
      if (this.restarts < 40) { this.restarts++; this._boot(); return; }
      this.listening = false;
      this._clearTimers();
      this.cb.onEnd && this.cb.onEnd(this.finalText, 'timeout');
    };

    this.rec = r;
    try { r.start(); } catch (e) { this._fail('start-failed'); return; }
    this._armSilence();
    if (!this.hardTimer) {
      this.hardTimer = setTimeout(() => {
        // 安全上限：仅停麦并提示手动提交，绝不自动推进（尊重「用户手动确认」原则）
        if (this.listening) {
          this.listening = false; this._clearTimers();
          try { r.stop(); } catch (e) {}
          this.cb.onMax && this.cb.onMax(this.finalText);
        }
      }, this.MAX_MS);
    }
    if (this.restarts === 0) this.cb.onStart && this.cb.onStart();
  },

  _armSilence() {
    clearTimeout(this.silenceTimer);
    // 关键改动：不再因静音自动结束作答。用户必须手动「确认回答完毕」才提交并进入下一题。
    this.cb.onSilenceReset && this.cb.onSilenceReset();   // 仅作「已停顿，可提交」的轻提示
  },
  _clearTimers() {
    clearTimeout(this.silenceTimer); this.silenceTimer = null;
    clearTimeout(this.hardTimer); this.hardTimer = null;
  },
  _fail(code) {
    this.listening = false;
    this._clearTimers();
    this.cb.onError && this.cb.onError(code);
  },

  finish(reason) {
    if (!this.listening) return;
    this.listening = false;
    this._clearTimers();
    const text = this.finalText;
    const r = this.rec;
    this.rec = null;
    try { r && r.stop(); } catch (e) { /* 忽略 */ }
    this.cb.onEnd && this.cb.onEnd(text, reason || 'manual');
  },

  stop() {
    this.listening = false;
    this._clearTimers();
    const r = this.rec;
    this.rec = null;
    try { r && r.stop(); } catch (e) { /* 忽略 */ }
  }
};

/* ---------- 麦克风电平：让波形反映真实拾音 ---------- */
const MIC = {
  stream: null, ctx: null, analyser: null, data: null, ok: false,
  open() {
    if (this.ok) return Promise.resolve(true);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return Promise.resolve(false);
    return navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
    }).then((st) => {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return false;
      this.stream = st;
      this.ctx = new AC();
      const src = this.ctx.createMediaStreamSource(st);
      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 256;
      this.analyser.smoothingTimeConstant = 0.75;
      src.connect(this.analyser);
      this.data = new Uint8Array(this.analyser.frequencyBinCount);
      this.ok = true;
      return true;
    }).catch(() => { this.close(); return false; });
  },
  level() {
    if (!this.ok || !this.analyser) return 0;
    this.analyser.getByteFrequencyData(this.data);
    let sum = 0;
    for (let i = 0; i < this.data.length; i++) sum += this.data[i];
    return Math.min(1, (sum / this.data.length) / 90);
  },
  close() {
    this.ok = false;
    try { this.stream && this.stream.getTracks().forEach(t => t.stop()); } catch (e) { /* 忽略 */ }
    try { this.ctx && this.ctx.close(); } catch (e) { /* 忽略 */ }
    this.stream = null; this.ctx = null; this.analyser = null; this.data = null;
  }
};

/* ---------- 面试流程入口 ---------- */
function startInterview() {
  TTS.warmup();                 // 借这次点击拿到用户激活，之后才允许出声
  toast('额度校验通过，正在生成本场考察点清单…');
  MIC.open();                   // 提前拿麦克风授权，避免第一题作答时才弹权限
  ivReset();                    // 新的一场：清掉上一场的结束态与残留计时
  setTimeout(() => go('interview'), 900);
}

/* ---------- 结束面试 ---------- */
/* 结束必须真的「收场」，而不只是跳到报告页：
   计时器、播报、识别、麦克风、波形、输入框全部停掉并复位，
   否则从报告页导航回面试页时，页面仍停在一个还在跑的旧场次上。 */
function openEndModal() {
  const meta = $('#endModalMeta');
  const gaps = Math.max(0, INTERVIEW_PLAN.length - ivAnswered);
  if (meta) meta.innerHTML = '已进行 <b>' + ivClockText() + '</b> · 已答 <b>' + ivAnswered + '</b> 题 · ' +
    '仍有 <span class="warn-text">' + gaps + ' 题未答</span>，结束将全部记为空缺并影响完整度评分。';
  $('#endModal').classList.add('show');
}
function closeEndModal() { $('#endModal').classList.remove('show'); }
$('#endModal').addEventListener('click', (e) => { if (e.target.id === 'endModal') closeEndModal(); });

function confirmEndInterview() {
  closeEndModal();
  ivEnded = true;                    // 先立结束旗：挡掉一切在途的 nextQuestion / setState 回调
  ivTeardown();
  ivMarkEnded('已手动结束');
  toast('面试已结束，正在生成评估报告…');
  setTimeout(() => go('report'), 900);
}

/* auto=true 用于 30 分钟上限的自动收尾，跳过确认 */
function endInterview(auto) {
  if (ivEnded) return;                       // 已结束的场次不重复收尾
  if (auto) {
    ivEnded = true;
    ivTeardown();
    ivMarkEnded('已达单场 30 分钟上限，自动收尾');
    toast('已达单场 30 分钟上限，正在自动收尾');
    setTimeout(() => go('report'), 900);
    return;
  }
  openEndModal();
}

/* 收场：停掉一切仍在运行的东西 */
function ivTeardown() {
  TTS.stop();
  ASR.stop();
  MIC.close();
  clearTimeout(ivGapTimer);
  clearTimeout(ivNextTimer); ivNextTimer = null;   // 关键：取消已排队的「出下一题」，否则结束后面试官还会接着问
  clearTimeout(ivTypeTimer);
  clearInterval(ivAnswerTimer);
  clearInterval(ivClockTimer); ivClockTimer = null;
  stopWave();
  ivToggle('#ivTextMode', false);
  ivToggle('#ivReadDone', false);
  ivToggle('#ivPermNotice', false);
  ivMarkSpeakingBubble(false);
  ivSetRecording(false);
  ivWarn30 = false; ivToggle('#ivWarn30', false);   // 收场即清除 30 分钟预警
  setState('idle');
}

/* 切到结束态：遮罩 + 禁用结束按钮 + 终止会话（下次需重新发起） */
function ivMarkEnded(reason) {
  ivEnded = true;
  ivStarted = false;
  ivActive = false;          // 关键：结束即终止会话，刷新/导航都不再自动重开
  const meta = $('#ivEndedMeta');
  if (meta) meta.textContent = reason + ' · 用时 ' + ivClockText();
  const btn = $('#ivEndBtn');
  if (btn) { btn.disabled = true; btn.textContent = '已结束'; }
  ivToggle('#ivEndedMask', true);
  ivToggle('#ivIdleMask', false);
  updateIvControls();    // 结束态禁用所有作答按钮
  updateRecoverBtn();    // 结束态隐藏恢复入口
}

/* 复位：发起新一场前调用，从头开始 */
function ivReset() {
  ivEnded = false;
  ivStarted = false;
  ivActive = true;           // 经「开始面试」启动会话
  ivSeconds = 0;
  ivQIdx = 0;
  ivAnswered = 0;
  ivAnswerTotalSecs = 0;
  ivPendingText = '';
  ivLastQuestionNode = null;
  clearInterviewChat();      // 清空对话区
  ivResetAnswerArea();
  $('#ivTimer').textContent = '00:00';
  updateAnsweredLabel();
  resetSidebar();            // 侧栏考察点/阶段归零
  const btn = $('#ivEndBtn');
  if (btn) { btn.disabled = false; btn.textContent = '结束面试'; }
  ivToggle('#ivEndedMask', false);
  ivToggle('#ivIdleMask', false);
  ivSetRecording(true);
  ivWarn30 = false; ivToggle('#ivWarn30', false);
  updateRecoverBtn();
  setState('idle');
}

/* 清空对话区：移除所有消息，只保留作答气泡 */
function clearInterviewChat() {
  const inner = $('#ivChat') ? $('#ivChat').querySelector('.iv-chat-inner') : null;
  if (!inner) return;
  const live = $('#ivLiveAnswer');
  Array.prototype.slice.call(inner.children).forEach(c => { if (c !== live) c.remove(); });
}

function ivClockText() {
  const mm = String(Math.floor(ivSeconds / 60)).padStart(2, '0');
  const ss = String(ivSeconds % 60).padStart(2, '0');
  return mm + ':' + ss;
}
function ivSetRecording(on) {
  const n = $('#ivRecDot');
  if (n) n.classList.toggle('off', !on);
}
/* 跳过本题：先确认，避免误触把题目直接记为空缺 */
function openSkipModal() {
  if (!(ivActive && !ivEnded)) return;
  $('#skipModal').classList.add('show');
}
function closeSkipModal() { $('#skipModal').classList.remove('show'); }
$('#skipModal').addEventListener('click', (e) => { if (e.target.id === 'skipModal') closeSkipModal(); });
function confirmSkip() {
  closeSkipModal();
  TTS.stop();
  toast('已跳过本题，本题标记为空缺并计入评分');
  ivAnswered++; updateAnsweredLabel();
  nextQuestion();
}

/* ---------- 面试状态机（事件驱动） ---------- */
let ivState = 'idle';
let ivSeconds = 0;
let ivClockTimer = null;
let ivWaveTimer = null;
let ivAnswerTimer = null;
let ivTypeTimer = null;
let ivGapTimer = null;
let ivNextTimer = null;
let ivStarted = false;
let ivEnded = false;
let ivActive = false;   // 是否有一场进行中的面试（经「发起面试→开始面试」启动，结束即置 false）
let ivWarn30 = false;   // 30 分钟上限的「还有 1 分钟」预警是否已触发（只提示一次）
let ivPendingText = '';
let ivAnswerStart = 0;
let ivLastQuestionNode = null;
const ivMode = { tts: true, asr: true };

/* 会话进度 */
let ivAnswered = 0;
let ivAnswerTotalSecs = 0;

const STATE_TEXT = {
  speaking:  '面试官正在提问…',
  listening: '正在聆听你，请开口作答',
  thinking:  'AI 正在思考下一题…',
  idle:      '已就绪'
};
const STATE_CLASS = { speaking: 'speaking', listening: 'listening', thinking: 'thinking', idle: '' };

function setState(s, opts) {
  opts = opts || {};
  /* 已结束的场次只允许回到 idle，绝不允许再启动任何面试动作（speaking/listening/thinking） */
  if (ivEnded && s !== 'idle') return;
  ivState = s;

  /* 严格互斥：任一状态下另一个引擎必须停住，否则面试官的声音会被识别成你的答案 */
  if (s !== 'speaking') { clearTimeout(ivGapTimer); TTS.stop(); }
  if (s !== 'listening') { ASR.stop(); }

  const dot = $('#ivStateDot');
  dot.className = 'state-dot ' + (STATE_CLASS[s] || '');

  const mic = $('#ivMicBtn');
  mic.disabled = (s === 'thinking');
  mic.classList.toggle('recording', s === 'listening');
  const micCap = $('#ivMicCap');
  if (s === 'speaking') { mic.textContent = '✋'; if (micCap) micCap.textContent = '打断面试官'; }
  else if (s === 'listening') { mic.textContent = '■'; if (micCap) micCap.textContent = '确认回答完毕'; }
  else if (s === 'thinking') { mic.textContent = '🎙'; if (micCap) micCap.textContent = '思考中…'; }
  else { mic.textContent = '🎙'; if (micCap) micCap.textContent = '准备中'; }

  ivToggle('#ivTextMode', s === 'listening' && !ivMode.asr);
  ivToggle('#ivReadDone', s === 'speaking' && !ivMode.tts);

  if (s === 'speaking') {
    $('#ivStateText').textContent = ivMode.tts ? STATE_TEXT.speaking : '请阅读题目，读完后点「我读完了」';
    $('#ivHint').innerHTML = ivMode.tts
      ? '按 <kbd>空格</kbd> 或点麦克风可打断面试官，立即转入聆听'
      : '当前环境不支持语音播报，已降级为文字阅读';
    if (ivMode.tts) {
      TTS.speak(opts.text || ivPendingText, {
        onStart: () => ivMarkSpeakingBubble(true),
        onEnd: () => { ivMarkSpeakingBubble(false); ivOpenMicAfterGap(400); },
        onUnavailable: () => ivDegrade('tts')
      });
    }
  } else if (s === 'listening') {
    $('#ivStateText').textContent = ivMode.asr ? STATE_TEXT.listening : '请用文字作答，写完点「确认回答完毕」进入下一题';
    $('#ivHint').innerHTML = ivMode.asr
      ? '正在聆听…说完后点「确认回答完毕」进入下一题 · 单次最长 3 分钟'
      : '文字模式不采集语音，「沟通表达」维度将标记为未提供语音数据';
    ivShowLiveAnswer();
    if (ivMode.asr) {
      ASR.start({
        onStart: () => { ivAnswerStart = performance.now(); startAnswerClock(); },
        onResult: (finalText, interim) => ivRenderResult(finalText, interim),
        onEnd: (text, reason) => finishAnswer(reason, text),
        onSilenceReset: ivNotePause,   // 静音后仅提示「可提交」，绝不再自动结束
        onMax: (t) => {
          stopWave(); clearInterval(ivAnswerTimer);   // 停麦后同步停波形与作答计时（已保留文本，等用户手动提交）
          toast('已达单次 3 分钟上限，已保留作答，请点「确认回答完毕」提交');
        },
        onUnavailable: () => ivDegrade('asr'),
        onError: (err) => ivAsrError(err)
      });
    } else {
      ivAnswerStart = performance.now();
      startAnswerClock();
      const ti = $('#ivTextInput'); if (ti) ti.focus();
    }
  } else if (s === 'thinking') {
    $('#ivStateText').textContent = STATE_TEXT.thinking;
    $('#ivHint').innerHTML = '正在根据你的作答决定：继续追问 / 进入下一题';
  } else {
    $('#ivStateText').textContent = STATE_TEXT.idle;
    $('#ivHint').innerHTML = '说完后点「确认回答完毕」进入下一题 · 单次最长 3 分钟';
  }

  /* 波形仅在语音聆听（ASR 可用）时启动；文字模式不显示假波形 */
  if (s === 'listening' && ivMode.asr) startWave(); else stopWave();

  /* 思考态：显示旋转加载；非思考态隐藏 */
  const spin = $('#ivThinkSpin'); if (spin) spin.style.display = (s === 'thinking') ? '' : 'none';

  /* 按钮可用态随状态机刷新 */
  updateIvControls();
}

/* 按钮可用态：随状态机与会话生命周期变化 */
function updateIvControls() {
  const active = ivActive && !ivEnded;
  const skip = $('#ivSkipBtn'), retake = $('#ivRetakeBtn'), demo = $('#ivDemoBtn'), submit = $('#ivSubmitBtn');
  if (skip) skip.disabled = !active;                              // 未开始 / 已结束：禁用跳过
  if (retake) retake.disabled = !(active && ivState === 'listening');  // 仅聆听中可「重说一次」
  if (demo) demo.disabled = !active || ivState === 'speaking';    // 提问中禁用「模拟作答演示」，避免打断面试官
  // 仅语音聆听态显示「确认回答完毕」（文字模式使用输入框自带的提交按钮）
  if (submit) submit.style.display = (active && ivState === 'listening' && ivMode.asr) ? '' : 'none';
}

/* 播报结束后留 400ms 再开麦，避开尾音被拾取 */
function ivOpenMicAfterGap(ms) {
  clearTimeout(ivGapTimer);
  ivGapTimer = setTimeout(() => { if (ivState === 'speaking') setState('listening'); }, ms || 400);
}

function ivToggle(sel, show) {
  const n = $(sel);
  if (n) n.style.display = show ? 'flex' : 'none';
}
function ivMarkSpeakingBubble(on) {
  if (ivLastQuestionNode) ivLastQuestionNode.classList.toggle('is-speaking', !!on);
}
function ivShowLiveAnswer() {
  $('#ivLiveAnswer').style.display = 'flex';
  $('#ivAnswerText').textContent = '';
  const it = $('#ivInterimText'); if (it) it.textContent = '';
  const cur = $('#ivCursor'); if (cur) cur.style.display = ivMode.asr ? 'none' : '';
}
function ivResetAnswerArea() {
  $('#ivLiveAnswer').style.display = 'none';
  $('#ivAnswerText').textContent = '';
  const it = $('#ivInterimText'); if (it) it.textContent = '';
  const ti = $('#ivTextInput'); if (ti) ti.value = '';
  $('#ivSpoken').textContent = '0.0';
  $('#ivSpeed').textContent = '0';
  $('#ivFiller').textContent = '0';
  $('#ivPause').textContent = '0';
  $('#ivAnswerTime').textContent = '00:00';
  const cur = $('#ivCursor'); if (cur) cur.style.display = '';
}

/* Web Speech 不返回词级时间戳，停顿与填充词只能按文本近似统计 */
function countFillers(t) {
  const m = String(t || '').match(/嗯+|啊+|呃+|哦+|那个|这个|就是说|然后|对吧|基本上|反正/g);
  return m ? m.length : 0;
}
function countPauses(t) {
  const m = String(t || '').match(/[，。、；：！？,.!?;:]/g);
  return m ? m.length : 0;
}
function ivRenderResult(finalText, interim) {
  $('#ivAnswerText').textContent = finalText;
  const it = $('#ivInterimText'); if (it) it.textContent = interim || '';
  const all = finalText + interim;
  const t = (performance.now() - ivAnswerStart) / 1000;
  $('#ivSpeed').textContent = t > 0.5 ? Math.round(all.length / (t / 60)) : 0;
  $('#ivFiller').textContent = countFillers(all);
  $('#ivPause').textContent = countPauses(all);
  const h = $('#ivHint');
  if (h) h.innerHTML = '正在聆听…说完后点「确认回答完毕」进入下一题 · 单次最长 3 分钟';
  $('#ivChat').scrollTop = $('#ivChat').scrollHeight;
}

function startAnswerClock() {
  clearInterval(ivAnswerTimer);
  const t0 = ivAnswerStart || performance.now();
  ivAnswerTimer = setInterval(() => {
    const t = (performance.now() - t0) / 1000;
    const mm = String(Math.floor(t / 60)).padStart(2, '0');
    const ss = String(Math.floor(t % 60)).padStart(2, '0');
    $('#ivAnswerTime').textContent = mm + ':' + ss;
    $('#ivSpoken').textContent = t.toFixed(1);
  }, 100);
}

function startWave() {
  stopWave();
  const box = $('#ivWave');
  if (!box) return;
  if (!box.childNodes.length) { for (let i = 0; i < 16; i++) box.appendChild(document.createElement('i')); }
  const bars = Array.prototype.slice.call(box.childNodes);
  const hist = [];
  for (let i = 0; i < bars.length; i++) hist.push(0);
  ivWaveTimer = setInterval(() => {
    const lv = MIC.ok ? MIC.level() : (0.18 + Math.random() * 0.28);
    hist.push(Math.min(1, lv * 1.5));
    hist.shift();
    for (let i = 0; i < bars.length; i++) {
      const v = hist[i];
      bars[i].style.height = (4 + v * 24).toFixed(1) + 'px';
      bars[i].style.opacity = (0.3 + v * 0.7).toFixed(2);
    }
  }, 70);
}
function stopWave() {
  if (ivWaveTimer) { clearInterval(ivWaveTimer); ivWaveTimer = null; }
  const box = $('#ivWave');
  if (box) Array.prototype.forEach.call(box.childNodes, (b) => { b.style.height = '4px'; b.style.opacity = '1'; });
}

function startInterviewClock() {
  TTS.init();
  ivRenderVoiceBadge();

  // 无进行中的会话：显示空态，绝不自动开考（仅「发起面试→开始面试」才会启动）
  if (!ivActive || ivEnded) {
    TTS.stop(); ASR.stop(); ivSetRecording(false);
    if (ivEnded) { ivToggle('#ivEndedMask', true); ivToggle('#ivIdleMask', false); }
    else { ivToggle('#ivIdleMask', true); ivToggle('#ivEndedMask', false); }
    updateIvControls();    // 未开始 / 已结束：禁用所有作答按钮
    return;
  }

  if (!ivClockTimer) {
    ivClockTimer = setInterval(() => {
      if (ivEnded) { clearInterval(ivClockTimer); ivClockTimer = null; return; }
      ivSeconds++;
      $('#ivTimer').textContent = ivClockText();
      // 提前 1 分钟预警：显示持久提示条，避免到点突然收尾
      if (!ivWarn30 && ivSeconds >= 1740) {
        ivWarn30 = true;
        ivToggle('#ivWarn30', true);
        toast('距离单场 30 分钟上限还有 1 分钟，将自动收尾，请尽快结束当前作答');
      }
      if (ivSeconds >= 1800) { ivToggle('#ivWarn30', false); toast('已达单场 30 分钟上限，正在自动收尾'); endInterview(true); }
    }, 1000);
  }

  // 首次进入：从第 1 题开始
  if (!ivStarted) {
    ivStarted = true;
    MIC.open().then((ok) => {
      if (!ok && ASR.supported && ivMode.asr) ivToggle('#ivPermNotice', true);
    });
    nextQuestion();
  }
}

/* 打断（barge-in） */
function bargeIn() {
  if (ivState !== 'speaking') return false;
  clearTimeout(ivGapTimer);
  TTS.stop();
  ivMarkSpeakingBubble(false);
  toast('已打断面试官');
  setState('listening');
  return true;
}
function toggleMic() {
  if (ivState === 'speaking') { bargeIn(); return; }
  if (ivState === 'thinking') return;
  if (ivState === 'listening') { submitAnswer(); return; }
  setState('listening');
}

function finishAnswer(reason, forcedText) {
  if (ivState !== 'listening') return;
  clearInterval(ivAnswerTimer);
  clearTimeout(ivTypeTimer);
  ASR.stop();

  let text = forcedText;
  if (text == null) {
    const it = $('#ivInterimText');
    text = ($('#ivAnswerText').textContent || '') + (it ? (it.textContent || '') : '');
  }
  text = String(text).trim();
  const secs = Math.max(1, (performance.now() - ivAnswerStart) / 1000);

  if (!text) {
    toast(reason === 'max' ? '已达单次 3 分钟上限' : '未采集到内容，本题标记为空缺');
    ivAnswered++; updateAnsweredLabel();   // 空缺也算已答，计入评分
    setState('thinking');
    clearTimeout(ivNextTimer);
    ivNextTimer = setTimeout(nextQuestion, 900);
    return;
  }

  $('#ivAnswerText').textContent = text;
  const it = $('#ivInterimText'); if (it) it.textContent = '';
  const speed = Math.round(text.length / (secs / 60));
  const fillers = countFillers(text), pauses = countPauses(text);
  $('#ivFiller').textContent = fillers;
  $('#ivPause').textContent = pauses;

  const body = $('#ivLiveAnswer').querySelector('.msg-body');
  const old = body.querySelector('.answer-metrics');
  if (old) old.remove();
  const div = document.createElement('div');
  div.className = 'answer-metrics';
  div.innerHTML =
    '<span class="am">时长 ' + Math.round(secs) + 's</span>' +
    '<span class="am">语速 ' + speed + ' 字/分</span>' +
    '<span class="am' + (pauses > 5 ? ' warn' : '') + '">停顿 ' + pauses + ' 次</span>' +
    '<span class="am' + (fillers > 5 ? ' warn' : '') + '">填充词 ' + fillers + ' 次</span>' +
    (ivMode.asr ? '<span class="am">近似值</span>' : '<span class="am">文字模式</span>');
  body.appendChild(div);
  const cur = $('#ivCursor'); if (cur) cur.style.display = 'none';

  ivAnswered++; ivAnswerTotalSecs += secs; updateAnsweredLabel();
  setState('thinking');
  clearTimeout(ivNextTimer);
  ivNextTimer = setTimeout(nextQuestion, 1600);
}

function submitTextAnswer() {
  const v = ($('#ivTextInput') && $('#ivTextInput').value || '').trim();
  if (!v) { toast('请先输入作答内容'); return; }
  finishAnswer('text', v);
}
function markQuestionRead() { if (ivState === 'speaking') setState('listening'); }
/* 手动提交：语音停麦后采集已落盘文本；文字读取输入框；提交后才进入下一题 */
function submitAnswer() {
  if (ivState !== 'listening') return;
  if (ivMode.asr) {
    const t = ASR.finalText || '';   // 停麦前已落盘的最终文本
    ASR.stop();                       // 仅停麦，不自动推进
    finishAnswer('manual', t);
  } else {
    submitTextAnswer();
  }
}
/* 静音后轻提示：已停顿，可点「确认回答完毕」提交（不再自动结束） */
function ivNotePause() {
  const h = $('#ivHint');
  if (h) h.innerHTML = '已停顿 · 确认回答完毕即可进入下一题';
}
function retakeAnswer() {
  if (ivState !== 'listening') { toast('当前没有进行中的作答'); return; }
  toast('已清空本次作答，请重说一次');
  ivResetAnswerArea();
  setState('listening');
}

/* 重听：不改动状态机；作答中重听会暂停作答，播完回到聆听重新作答 */
function replayBubble(node) {
  const msg = node.closest ? node.closest('.msg') : node.parentNode.parentNode;
  const b = msg ? msg.querySelector('.bubble') : null;
  if (!b) return;
  if (!ivMode.tts || !TTS.supported) { toast('当前环境不支持语音播报'); return; }

  const wasListening = ivState === 'listening';
  if (wasListening) {
    ASR.stop();
    clearInterval(ivAnswerTimer);
    clearTimeout(ivTypeTimer);
    stopWave();
  }

  TTS.stop();
  ivMarkSpeakingBubble(false);
  msg.classList.add('is-speaking');
  TTS.speak(b.textContent.trim(), {
    onEnd: () => {
      msg.classList.remove('is-speaking');
      if (wasListening) setState('listening');   // 重听完回到聆听，重新作答
    },
    onUnavailable: () => { msg.classList.remove('is-speaking'); ivDegrade('tts'); }
  });
}

/* ---------- 降级与能力提示 ---------- */
function ivRenderVoiceBadge() {
  const n = $('#ivVoiceBadge');
  if (!n) return;
  const t = TTS.supported && ivMode.tts, a = ASR.supported && ivMode.asr;
  if (t && a) { n.className = 'badge badge-ok'; n.textContent = '语音双向可用'; }
  else if (t) { n.className = 'badge badge-warn'; n.textContent = '仅播报可用'; }
  else if (a) { n.className = 'badge badge-warn'; n.textContent = '仅识别可用'; }
  else { n.className = 'badge badge-danger'; n.textContent = '语音不可用 · 文字模式'; }
  n.title = '播报音色：' + (TTS.voice ? TTS.voice.name : (TTS.supported ? '系统默认' : '不支持'));
  const btn = $('#ivTtsBtn');
  if (btn) btn.textContent = ivMode.tts ? '播报开' : '播关停';
  updateRecoverBtn();
}
/* 降级后出现的「恢复语音」入口：仅当确实处于降级态才显示 */
function updateRecoverBtn() {
  const b = $('#ivRecoverBtn');
  if (!b) return;
  const degraded = (TTS.supported && !ivMode.tts) || (ASR.supported && !ivMode.asr);
  b.style.display = (ivActive && degraded) ? 'inline-flex' : 'none';
}
/* 手动恢复语音：把被降级的能力重新打开（麦克风需重新授权） */
function recoverVoice() {
  let changed = false;
  if (TTS.supported && !ivMode.tts) { ivMode.tts = true; changed = true; }
  if (ASR.supported && !ivMode.asr) {
    changed = true;
    MIC.open().then((ok) => {
      if (ok) {
        ivMode.asr = true;
        ivRenderVoiceBadge();
        if (ivState === 'listening') setState('listening');
        toast('麦克风已恢复，可以开口作答');
      } else {
        toast('麦克风仍不可用，请在系统设置中授权后重试');
      }
    });
  }
  ivRenderVoiceBadge();
  if (changed) {
    if (ivMode.tts && ivState === 'speaking') setState('speaking', { text: ivPendingText });
  }
}
function ivDegrade(which) {
  if (which === 'tts') {
    if (!ivMode.tts) return;
    ivMode.tts = false;
    toast('当前浏览器不支持语音播报，已降级为文字阅读');
  } else {
    if (!ivMode.asr) return;
    ivMode.asr = false;
    toast('无法使用语音识别，已降级为文字作答');
  }
  ivRenderVoiceBadge();
  if (which === 'tts' && ivState === 'speaking') setState('speaking', { text: ivPendingText });
  if (which === 'asr' && ivState === 'listening') setState('listening');
}
function ivAsrError(err) {
  const map = {
    'not-allowed': '麦克风权限被拒绝，已切换为文字作答',
    'service-not-allowed': '系统未开放语音识别服务，已切换为文字作答',
    'network': '识别服务不可达（Chrome 识别依赖 Google 服务），已切换为文字作答',
    'audio-capture': '没有检测到可用的麦克风，已切换为文字作答',
    'start-failed': '语音识别启动失败，已切换为文字作答'
  };
  toast(map[err] || ('语音识别出错（' + err + '），已切换为文字作答'));
  ivMode.asr = false;
  ivRenderVoiceBadge();
  if (ivState === 'listening') setState('listening');
}
function enterTextMode(manual) {
  // 仅关闭语音识别、改用文字作答；播报(TTS)由 toggleTTS 独立控制，切换文字作答不应连带关掉 AI 语音
  ivMode.asr = false;
  TTS.stop(); ASR.stop();
  ivRenderVoiceBadge();
  ivToggle('#ivPermNotice', false);
  toast(manual ? '已改用文字作答，AI 仍会语音播报题目' : '麦克风不可用，已改用文字作答，AI 仍会语音播报题目');
  if (ivState === 'speaking') setState('speaking', { text: ivPendingText });
  else if (ivState === 'listening') setState('listening');
}
function requestMic() {
  MIC.open().then((ok) => {
    if (!ok) { ivAsrError('audio-capture'); return; }
    ivMode.asr = true;
    ivRenderVoiceBadge();
    ivToggle('#ivPermNotice', false);
    toast('麦克风已就绪，可以开口作答');
    if (ivState === 'idle') setState('listening');
  });
}
function toggleTTS() {
  if (!TTS.supported) { toast('当前浏览器不支持语音播报'); return; }
  ivMode.tts = !ivMode.tts;
  if (!ivMode.tts) TTS.stop();
  ivRenderVoiceBadge();
  toast(ivMode.tts ? '已开启语音播报' : '已关闭语音播报');
  if (ivMode.tts && ivState === 'speaking') setState('speaking', { text: ivPendingText });
}

/* ---------- 出题 ---------- */
/* ---------- 出题：会话进度 + 自动收尾 ---------- */
const STAGE_ORDER = ['P1', 'P2', 'P3', 'P4', 'P5'];
const STAGE_NAME = { P1: 'P1 开场', P2: 'P2 简历深挖', P3: 'P3 专业能力', P4: 'P4 行为面试', P5: 'P5 反向提问' };

/* 完整面试计划（11 题：9 个考察点 + P4 行为题 + P5 反向提问），每次从第 1 题开始 */
const INTERVIEW_PLAN = [
  { stage: 'P1', kp: '自我介绍的结构与重点', text: '你好，我是今天的面试官。先简单做个自我介绍吧，重点说说你认为和这个岗位最相关的经历。' },
  { stage: 'P2', kp: '可视化搭建平台的技术选型', text: '你提到搭建平台服务了五条业务线，这个规模不小。当时为什么选择自研，而不是用现成的低代码方案？' },
  { stage: 'P2', kp: '组件库重构的个人贡献', text: '组件库重构这件事，你个人在其中具体负责了哪些部分？' },
  { stage: 'P2', kp: '性能优化专项的量化结果', text: '性能优化专项最后的效果怎么样？有没有具体的量化数据？' },
  { stage: 'P3', kp: 'React 渲染机制与调优手段', text: '好的。下一个问题：在 React 里，一个列表页滚动时明显卡顿，你会从哪几个方向去排查和优化？' },
  { stage: 'P3', kp: 'TypeScript 工程化落地', text: '你在项目里是怎么推动 TypeScript 落地的？遇到过哪些阻力，怎么解决的？' },
  { stage: 'P3', kp: '前端工程化与构建优化', text: '如果让你从零搭一套前端工程化体系，你会包含哪些部分？' },
  { stage: 'P3', kp: '跨端方案选型判断', text: '如果新业务同时要做 App 和小程序，你会怎么选型？为什么？' },
  { stage: 'P4', kp: '团队协作与冲突处理', text: '讲一次你和同事在技术方案上有分歧的经历，最后是怎么收敛的？' },
  { stage: 'P4', kp: null, text: '讲一次你在压力下按时交付项目的经历。' },
  { stage: 'P5', kp: null, text: '面试到这里差不多了，你有什么想问我的吗？关于团队、岗位或公司都可以。' }
];
let ivQIdx = 0;

function nextQuestion() {
  if (ivEnded || !ivActive) return;   // 已结束 / 未启动，都不出题

  // 自动收尾：题目已全部出完
  if (ivQIdx >= INTERVIEW_PLAN.length) {
    toast('本场考察点已全部覆盖，正在收尾生成报告…');
    endInterview(true);
    return;
  }

  const q = INTERVIEW_PLAN[ivQIdx];
  ivQIdx++;
  const node = document.createElement('div');
  node.className = 'msg';
  node.innerHTML = '<div class="msg-avatar ai">AI</div><div class="msg-body">' +
    '<div class="msg-name">AI 面试官 <span class="badge badge-brand">' + STAGE_NAME[q.stage] + '</span> ' +
    (q.kp ? '<span class="chip">考察点：' + q.kp + '</span>' : '') + '</div>' +
    '<div class="bubble">' + q.text + '</div>' +
    '<div class="bubble-actions"><span onclick="replayBubble(this)">🔊 重听</span></div></div>';
  $('#ivChat').querySelector('.iv-chat-inner').appendChild(node);
  ivLastQuestionNode = node;

  ivResetAnswerArea();
  ivPendingText = q.text;
  setState('speaking', { text: q.text });
  $('#ivChat').scrollTop = $('#ivChat').scrollHeight;

  if (q.kp) markKpCurrent(q.kp);
  updateProgress(q.stage);
}

/* 考察点：当前题标 ◉，之前已完成的题标 ✓ */
function markKpCurrent(kpName) {
  const items = $$('.kp-item');
  items.forEach(n => {
    if (n.classList.contains('current')) {
      n.classList.remove('current'); n.classList.add('done');
      const ic = n.querySelector('.kp-ic'); if (ic) ic.textContent = '✓';
    }
  });
  const idx = items.findIndex(n => n.textContent.indexOf(kpName) >= 0);
  if (idx >= 0) {
    items[idx].classList.remove('done'); items[idx].classList.add('current');
    const ic = items[idx].querySelector('.kp-ic'); if (ic) ic.textContent = '◉';
  }
}

/* 侧栏进度：阶段高亮 + 考察点覆盖计数 */
function updateProgress(currentStage) {
  const items = $$('.kp-item');
  const covered = items.filter(n => n.classList.contains('done') || n.classList.contains('current')).length;
  const kpEl = $('#kpCovered');
  if (kpEl && items.length) kpEl.textContent = covered + ' / ' + items.length + ' 已覆盖';

  const curIdx = STAGE_ORDER.indexOf(currentStage);
  $$('.stage-item').forEach(item => {
    const sid = item.dataset.stage;
    if (!sid) return;
    const idx = STAGE_ORDER.indexOf(sid);
    const dot = item.querySelector('.stage-dot');
    if (idx < curIdx) {
      item.classList.add('done'); item.classList.remove('active');
      if (dot) dot.textContent = '✓';
    } else if (idx === curIdx) {
      item.classList.remove('done'); item.classList.add('active');
    } else {
      item.classList.remove('done', 'active');
    }
  });
}

/* 顶栏：已答题数 + 平均作答时长 */
function updateAnsweredLabel() {
  const el = $('#ivAnsweredLabel');
  if (!el) return;
  const avg = ivAnswered ? Math.round(ivAnswerTotalSecs / ivAnswered) : 0;
  el.textContent = '已答 ' + ivAnswered + ' 题 · 平均作答 ' + avg + ' 秒';
}

/* 侧栏归零：考察点全部 ○、阶段全部待开始、计数 0/9 */
function resetSidebar() {
  $$('.kp-item').forEach(n => {
    n.classList.remove('done', 'current');
    const ic = n.querySelector('.kp-ic'); if (ic) ic.textContent = '○';
  });
  $$('.stage-item').forEach(n => n.classList.remove('done', 'active'));
  const items = $$('.kp-item');
  const kpEl = $('#kpCovered');
  if (kpEl && items.length) kpEl.textContent = '0 / ' + items.length + ' 已覆盖';
}

/* ---------- 演示作答（无麦克风时兜底演示） ---------- */
const DEMO_ANSWER = '我会先确认卡顿发生在哪个阶段，是渲染太重还是滚动事件触发太频繁。一般用 Performance 面板录一段，看长任务出现在哪，再决定用 memo、虚拟列表还是节流去优化。之前在做搭建平台的时候，编辑器画布就遇到过类似问题，最后是通过拆分组件和节流重排解决的。';

function startDemoAnswer() {
  clearTimeout(ivTypeTimer);
  setState('listening');
  ASR.stop();                       // 演示模式不启用真实识别
  let i = 0, fillers = 0, pauses = 0;
  const type = () => {
    if (ivState !== 'listening') return;
    if (i >= DEMO_ANSWER.length) { finishAnswer('demo', DEMO_ANSWER); return; }
    const ch = DEMO_ANSWER[i];
    $('#ivAnswerText').textContent += ch;
    if ('，。、'.indexOf(ch) >= 0) {
      pauses++;
      $('#ivPause').textContent = pauses;
      i++;
      ivTypeTimer = setTimeout(type, 420);
      return;
    }
    i++;
    if (i % 37 === 0) { fillers++; $('#ivFiller').textContent = fillers; }
    $('#ivChat').scrollTop = $('#ivChat').scrollHeight;
    ivTypeTimer = setTimeout(type, 55 + Math.random() * 60);
  };
  type();
}

/* 空格打断 */
document.addEventListener('keydown', (e) => {
  if (e.code === 'Space' && $('#page-interview').classList.contains('active')) {
    const el = document.activeElement;
    // 聚焦输入框/按钮/链接等可交互元素时，让元素自身处理空格，避免「空格打断」与按钮点击同时触发
    if (el && /INPUT|TEXTAREA|BUTTON|SELECT|A/.test(el.tagName)) return;
    e.preventDefault();
    bargeIn();
  }
});

/* ---------- 主题：浅色 / 深色 ---------- */
const THEME_KEY = 'ai-interview-theme';

function currentTheme() {
  return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
}
function applyTheme(t, animate) {
  const root = document.documentElement;
  if (animate) {
    root.classList.add('theme-anim');
    clearTimeout(applyTheme._timer);
    applyTheme._timer = setTimeout(() => root.classList.remove('theme-anim'), 260);
  }
  root.setAttribute('data-theme', t);
  tkReset();                                   // 令牌缓存失效，图表下次绘制即取新色
  const dark = t === 'dark';
  const set = (id, v) => { const n = $(id); if (n) n.textContent = v; };
  set('#themeIcon', dark ? '☀' : '☾');
  set('#themeText', dark ? '浅色' : '深色');
  set('#loginThemeIcon', dark ? '☀' : '☾');
  set('#loginThemeText', dark ? '浅色' : '深色');
}
function toggleTheme() {
  const next = currentTheme() === 'dark' ? 'light' : 'dark';
  applyTheme(next, true);
  try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* 隐私模式下忽略 */ }
  initCharts();                                // 图表为内联 SVG，需整体重绘换色
  toast(next === 'dark' ? '已切换到深色模式' : '已切换到浅色模式');
}
function initTheme() {
  let t = currentTheme();
  if (!document.documentElement.hasAttribute('data-theme')) {
    try { t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; }
    catch (e) { t = 'light'; }
  }
  applyTheme(t, false);
}

/* ---------- 初始化渲染 ---------- */
function initCharts() {
  radar('homeRadar', DIMS, DIMS.map(d => d.score), DIMS.map(d => d.base), { r: 84, cyOffset: -6, fontSize: 11 });
  radar('reportRadar', DIMS, DIMS.map(d => d.score), DIMS.map(d => d.base), { r: 96, cyOffset: -8, fontSize: 12, showScore: true });
  ring('reportRing', 73);
  renderDimList();
  renderLegend();
  trendChart();
  renderCalendar();
  // 运营后台暂无真实数据，柱状图与迷你走势图已改为「暂无数据」空态占位，不再渲染假数据
}

$$('#trendSeg button').forEach(b => b.addEventListener('click', () => {
  const n = parseInt(b.dataset.range, 10);
  // 免费版不可切换到「近 8 场」（全量），严格按会员制度
  if (n === 8 && !isMember()) { toast('近 8 场（全量）为会员权益，升级后可查看'); return; }
  $$('#trendSeg button').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  const offset = Math.max(0, TREND_BASE_LABELS.length - n);
  TREND_LABELS.splice(0, TREND_LABELS.length);
  TREND_BASE_LABELS.slice(offset).forEach(x => TREND_LABELS.push(x));
  Object.keys(TREND).forEach(k => { TREND[k] = TREND_BASE[k].slice(offset); });
  trendChart();
  toast(n === 5 ? '已切换为近 5 场' : '已显示全部 8 场');
}));

document.addEventListener('DOMContentLoaded', function () {
  initTheme();
  initCharts();
  renderJobs();                // 渲染目标岗位列表（简历管理页 + 发起面试页）
  TTS.init();                 // 尽早加载音色列表，getVoices() 首次通常返回空
  ivRenderVoiceBadge();
  loadAuth();                 // 恢复上次登录态
  applyAccessControl();       // 按身份应用运营后台可见性与会员权限
});

/* 文字作答：Ctrl + Enter 提交 */
document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    const ti = $('#ivTextInput');
    if (ti && document.activeElement === ti) { e.preventDefault(); submitAnswer(); }
  }
});
