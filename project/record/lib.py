"""Drives the browser and saves one picture per video frame, so that the motion is smooth however slow the page is."""

import asyncio, base64, json, math, os, sys, time
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.environ.get("FOOTAGE_OUT", ROOT + "/footage_new")  # recordings never overwrite footage/


class Ctx:
    pass


async def attach(w, h, scale, mobile=False):
    """connects to the browser that make.sh serve chrome started"""
    x = Ctx()
    x.p = await async_playwright().start()
    x.b = await x.p.chromium.connect_over_cdp("http://127.0.0.1:" + os.environ.get("CDP_PORT", "9333"))
    x.c = x.b.contexts[0]
    x.pg = x.c.pages[-1] if x.c.pages else await x.c.new_page()
    x.cdp = await x.c.new_cdp_session(x.pg)
    await x.cdp.send(
        "Emulation.setDeviceMetricsOverride",
        {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": mobile},
    )
    return x


async def shot(x, n):
    r = await x.cdp.send("Page.captureScreenshot", {"format": "png"})
    os.makedirs(NEW + "/shots", exist_ok=True)
    open(f"{NEW}/shots/{n}.png", "wb").write(base64.b64decode(r["data"]))


class Rec:
    """Frame-stepped capture: one browser action step per video frame. Cursor is logged, drawn later."""

    def __init__(s, x, name):
        s.x = x
        s.d = f"{NEW}/{name}"
        os.makedirs(s.d, exist_ok=True)
        for f in os.listdir(s.d):
            os.remove(f"{s.d}/{f}")
        s.n = 0
        s.log = []
        s.cur = (720, 405)
        s.down = False
        s.marks = {}

    async def frame(s, k=1):
        r = await s.x.cdp.send(
            "Page.captureScreenshot", {"format": "jpeg", "quality": 94, "optimizeForSpeed": True}
        )
        open(f"{s.d}/{s.n:05d}.jpg", "wb").write(base64.b64decode(r["data"]))
        for _ in range(k):
            s.log.append([s.n, s.cur[0], s.cur[1], int(s.down)])
        s.n += 1

    def mark(s, m):
        s.marks[m] = len(s.log)

    async def move(s, x1, y1, n=20, bow=0.08):
        x0, y0 = s.cur
        dx, dy = x1 - x0, y1 - y0
        for i in range(1, n + 1):
            t = i / n
            e = t * t * t * (t * (6 * t - 15) + 10)
            b = math.sin(math.pi * e) * bow
            s.cur = (x0 + dx * e - dy * b, y0 + dy * e + dx * b)
            await s.x.pg.mouse.move(*s.cur)
            await s.frame()

    async def path(s, pts, n=45):
        L = [0]
        for a, b in zip(pts, pts[1:]):
            L.append(L[-1] + math.dist(a, b))
        for i in range(1, n + 1):
            t = i / n
            e = (t * t * (3 - 2 * t)) * L[-1]
            j = max(k for k in range(len(L)) if L[k] <= e + 1e-9)
            j = min(j, len(pts) - 2)
            f = (e - L[j]) / max(L[j + 1] - L[j], 1e-9)
            s.cur = tuple(pts[j][q] + (pts[j + 1][q] - pts[j][q]) * f for q in (0, 1))
            await s.x.pg.mouse.move(*s.cur)
            await s.frame()

    async def press(s):
        await s.x.pg.mouse.down()
        s.down = True

    async def release(s):
        await s.x.pg.mouse.up()
        s.down = False

    async def click(s):
        await s.press()
        await s.frame(2)
        await s.release()
        await s.frame(2)

    async def live(s, n, ms=30):
        for _ in range(n):
            await s.x.pg.wait_for_timeout(ms)
            await s.frame()

    async def settle(s, sec):
        await s.x.pg.wait_for_timeout(int(sec * 1000))

    def save(s):
        json.dump({"log": s.log, "marks": s.marks}, open(f"{s.d}/log.json", "w"))
        print(s.d, "src frames", s.n, "video frames", len(s.log), s.marks)


DROPJS = """(o)=>{const f=document.getElementById('__tmpf').files[0];const dt=new DataTransfer();dt.items.add(f);
const el=document.elementFromPoint(o.x,o.y)||document.body;for(const t of o.types)el.dispatchEvent(new DragEvent(t,{bubbles:true,cancelable:true,dataTransfer:dt,clientX:o.x,clientY:o.y}));return el.className}"""


async def arm_file(pg, path):
    """puts a file where DROPJS can take it for drag and drop"""
    await pg.evaluate(
        "()=>{const i=document.createElement('input');i.type='file';i.id='__tmpf';i.style.display='none';document.documentElement.appendChild(i)}"
    )
    await pg.set_input_files("#__tmpf", path)


# --- controls of the app
async def dataset(pg, name, wait=8):
    await pg.evaluate("(n)=>document.querySelector('#crb_file_selector').selectize.setValue(n)", name)
    await pg.wait_for_timeout(int(wait * 1000))


async def nav(pg, name, wait=8):
    await pg.get_by_role("link", name=name).first.click()
    await pg.wait_for_timeout(int(wait * 1000))


async def sel(pg, id, v, wait=3):
    await pg.evaluate(
        "([i,v])=>{const e=document.getElementById(i);if(e.selectize)e.selectize.setValue(v);else{e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))}}",
        [id, v],
    )
    await pg.wait_for_timeout(int(wait * 1000))


async def slider(pg, id, v):
    await pg.evaluate(
        "([i,v])=>{$('#'+i).data('ionRangeSlider').update({from:v});$('#'+i).trigger('change').trigger('input')}",
        [id, v],
    )
    await pg.wait_for_timeout(1200)


async def num(pg, id, v):
    await pg.evaluate(
        "([i,v])=>{const e=document.getElementById(i);if($(e).data('ionRangeSlider')){$(e).data('ionRangeSlider').update({from:v})}else{e.value=v};$(e).trigger('input').trigger('change')}",
        [id, v],
    )
