"""Генерує UML Use Case діаграму (SVG + PNG)."""
import math, sys, pathlib
from playwright.sync_api import sync_playwright

W, H = 1720, 1140
RX, RY = 158, 25
out = []
def add(s): out.append(s)

def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

ACT_FILL = {"client": "#fde8d7", "admin": "#d9ecfb", "sys": "#e6f5e1"}
UC = {}
def uc(key, x, y, text, kind="client", rx=RX):
    UC[key] = (x, y, rx)
    lines = text.split("|")
    add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{RY}" fill="{ACT_FILL[kind]}" stroke="#555" stroke-width="1.3"/>')
    for i, ln in enumerate(lines):
        dy = (i - (len(lines) - 1) / 2) * 16 + 5
        add(f'<text x="{x}" y="{y + dy}" text-anchor="middle" font-size="14">{esc(ln)}</text>')

ACT = {}
def actor(key, x, y, text, stereo=None):
    ACT[key] = (x, y)
    add(f'<g stroke="#222" stroke-width="2" fill="none">'
        f'<circle cx="{x}" cy="{y-38}" r="12" fill="#fff"/>'
        f'<line x1="{x}" y1="{y-26}" x2="{x}" y2="{y+6}"/>'
        f'<line x1="{x-18}" y1="{y-16}" x2="{x+18}" y2="{y-16}"/>'
        f'<line x1="{x}" y1="{y+6}" x2="{x-15}" y2="{y+30}"/>'
        f'<line x1="{x}" y1="{y+6}" x2="{x+15}" y2="{y+30}"/></g>')
    ty = y + 50
    if stereo:
        add(f'<text x="{x}" y="{ty}" text-anchor="middle" font-size="12" fill="#555">«{stereo}»</text>'); ty += 17
    for i, ln in enumerate(text.split("|")):
        add(f'<text x="{x}" y="{ty + i*17}" text-anchor="middle" font-size="15" font-weight="bold">{esc(ln)}</text>')

def edge_point(key, tx, ty):
    x, y, rx = UC[key]
    a = math.atan2(ty - y, tx - x)
    # точка на еліпсі в напрямку (tx, ty)
    t = math.atan2(math.sin(a) * rx, math.cos(a) * RY)
    return x + rx * math.cos(t), y + RY * math.sin(t)

def assoc(a, u, color="#777"):
    ax, ay = ACT[a]
    sx = ax + (22 if UC[u][0] > ax else -22)
    sy = ay - 10
    ex, ey = edge_point(u, sx, sy)
    add(f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="1.1"/>')

def arrowhead(x1, y1, x2, y2, hollow=False, size=12):
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - size * math.cos(a - 0.45), y2 - size * math.sin(a - 0.45))
    p2 = (x2 - size * math.cos(a + 0.45), y2 - size * math.sin(a + 0.45))
    if hollow:
        add(f'<polygon points="{x2},{y2} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="#fff" stroke="#222" stroke-width="1.5"/>')
    else:
        add(f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {x2:.1f},{y2:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="none" stroke="#c0392b" stroke-width="1.5"/>')

def dep(src, dst, label):
    sx0, sy0, _ = UC[src]; dx0, dy0, _ = UC[dst]
    sx, sy = edge_point(src, dx0, dy0); ex, ey = edge_point(dst, sx0, sy0)
    add(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#c0392b" stroke-width="1.5" stroke-dasharray="7,5"/>')
    arrowhead(sx, sy, ex, ey)
    mx, my = (sx + ex) / 2, (sy + ey) / 2
    add(f'<rect x="{mx-38}" y="{my-11}" width="76" height="17" fill="#fff" opacity="0.9"/>')
    add(f'<text x="{mx}" y="{my+2}" text-anchor="middle" font-size="12.5" fill="#c0392b">«{label}»</text>')

def gen(child, parent):
    cx, cy = ACT[child]; px, py = ACT[parent]
    sy = cy - 52; ey = py + 58 + (17 if parent == "user" else 0) + (17 if parent == "user" else 0)
    add(f'<line x1="{cx}" y1="{sy}" x2="{px}" y2="{ey}" stroke="#222" stroke-width="1.5"/>')
    arrowhead(cx, sy, px, ey, hollow=True, size=16)

def package(x, y, w, h, title):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fafafa" stroke="#999" stroke-dasharray="5,4"/>')
    add(f'<text x="{x+10}" y="{y+19}" font-size="13.5" font-weight="bold" fill="#666">{esc(title)}</text>')

# ---- межа системи ----
BX0, BX1 = 300, 1555
add(f'<rect x="{BX0}" y="20" width="{BX1-BX0}" height="{H-40}" rx="10" fill="#fff" stroke="#e07b39" stroke-width="2"/>')
add(f'<text x="{(BX0+BX1)/2}" y="45" text-anchor="middle" font-size="17" font-weight="bold">Система «FleetManager» — управління автопарком</text>')

# ---- пакети ----
package(318, 62, 812, 155, "Загальне")
package(318, 238, 812, 340, "Поїздки")
package(318, 600, 395, 165, "Водії")
package(735, 600, 395, 300, "Автомобілі")
package(318, 935, 395, 170, "Адміністрування")
package(735, 935, 395, 170, "Огляд")
package(1150, 62, 390, 230, "Витрати та страхування")
package(1150, 315, 390, 220, "Звіти")
package(1150, 560, 390, 185, "Сповіщення")
package(1150, 790, 390, 225, "Технічне обслуговування")

# ---- прецеденти ----
uc("login", 515, 115, "Увійти в систему")
uc("notif", 515, 175, "Переглянути сповіщення")
uc("mytrips", 515, 290, "Переглянути свої поїздки")
uc("plan", 515, 352, "Запланувати поїздку")
uc("start", 515, 414, "Почати поїздку")
uc("finish", 515, 476, "Завершити поїздку|(ввести пробіг)")
uc("cancel", 515, 538, "Скасувати поїздку")
uc("admit", 935, 383, "Перевірити допуск|до поїздки", "sys")
uc("mileage", 935, 500, "Оновити пробіг|автомобіля", "sys")
uc("drv", 515, 655, "Вести базу водіїв|(посвідчення, медогляд)")
uc("drvview", 515, 722, "Переглянути картку водія")
uc("veh_add", 932, 655, "Зареєструвати автомобіль")
uc("veh_edit", 932, 715, "Редагувати дані автомобіля")
uc("veh_fc", 932, 775, "Переглянути стан|і прогноз ТО")
uc("veh_dec", 932, 855, "Списати автомобіль", "admin")
uc("users", 515, 990, "Керувати користувачами|та ролями", "admin")
uc("settings", 515, 1060, "Змінити налаштування|(інтервали, стратегія ТО)", "admin")
uc("dash", 932, 1025, "Переглянути зведення|автопарку")
uc("exp", 1345, 112, "Додати витрату|(пальне, ремонт, інше)")
uc("policy", 1345, 177, "Додати страховий поліс")
uc("explist", 1345, 240, "Переглянути витрати|за період")
uc("report", 1345, 372, "Переглянути звіт|(завантаженість, витрати,|аналітика)")
uc("export", 1345, 480, "Експортувати звіт|(CSV / JSON)")
uc("check", 1345, 615, "Перевірити терміни|(ТО, страховка, документи)")
uc("create_n", 1345, 700, "Створити сповіщення", "sys")
uc("read", 935, 175, "Позначити прочитаним")
uc("mplan", 1345, 870, "Запланувати ТО")
uc("mdone", 1345, 950, "Виконати ТО|(дата, пробіг, вартість)")

# ---- актори ----
actor("user", 85, 150, "Авторизований|користувач")
actor("driver", 205, 400, "Водій")
actor("disp", 85, 690, "Диспетчер")
actor("admin", 205, 1010, "Адміністратор")
actor("timer", 1638, 640, "Планувальник|(таймер)", stereo="system")

gen("driver", "user"); gen("disp", "user"); gen("admin", "disp")

for u in ("login", "notif"): assoc("user", u)
for u in ("mytrips", "start", "finish"): assoc("driver", u)
for u in ("plan", "start", "finish", "cancel", "drv", "drvview", "veh_add", "veh_edit", "veh_fc",
          "dash", "exp", "policy", "explist", "report", "check", "mplan", "mdone"):
    assoc("disp", u, "#9a9a9a")
for u in ("users", "settings", "veh_dec"): assoc("admin", u, "#2f6fb0")
assoc("timer", "check", "#2e7d32")

dep("plan", "admit", "include"); dep("start", "admit", "include")
dep("finish", "mileage", "include"); dep("check", "create_n", "include")
dep("export", "report", "extend"); dep("read", "notif", "extend"); dep("mdone", "mileage", "include")

# ---- легенда ----
lx, ly = 1165, 1032
add(f'<g font-size="12.5"><text x="{lx}" y="{ly}" font-weight="bold">Позначення</text>')
for i, (k, t) in enumerate((("client", "дії користувачів"), ("admin", "лише адміністратор"), ("sys", "виконує система"))):
    add(f'<ellipse cx="{lx+16}" cy="{ly+22+i*24}" rx="14" ry="8" fill="{ACT_FILL[k]}" stroke="#555"/>'
        f'<text x="{lx+36}" y="{ly+26+i*24}">{t}</text>')
add('</g>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Arial, Helvetica, sans-serif"><rect width="100%" height="100%" fill="#fff"/>' + "".join(out) + "</svg>")
dst = pathlib.Path(sys.argv[1])
dst.with_suffix(".svg").write_text(svg)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(device_scale_factor=2, viewport={"width": W, "height": H})
    pg.set_content(f"<html><body style='margin:0'>{svg}</body></html>")
    pg.screenshot(path=str(dst.with_suffix(".png")), clip={"x": 0, "y": 0, "width": W, "height": H})
    b.close()
print("ok")
