"""Records the scenes with the real app -> footage_new/<scene>/. Usage: scenes.py <scene ...>

tour linked allen allenz ren genes speed    port 7461, make.sh serve viewer
builder2                                    port 7462, make.sh serve builder
built                                       port 7463, make.sh serve built
bench                                       measures the time from choosing a gene to the new plot, 30 genes

Good to know:
- "speed" is recorded in real time with time stamps; all other scenes picture by picture.
- The mouse pointer is only logged and drawn later (compose/scenes.py).
- The mouse wheel does not zoom in the app; the scenes use the zoom buttons and the pan tool.
- The sidebar has to be opened before a page can be chosen.
- builder2 (1440 x 1000) and allenz (1440 x 960) need a higher window; vh in compose/timeline.py says so.
- A newly built app shows only part of the cells by default; "built" sets it to 100 %."""

import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

V = "http://127.0.0.1:7461/"
DSF = 2.6667


def sm(t):
    return t * t * t * (t * (6 * t - 15) + 10)


async def fresh(url, h=810, scale=DSF):
    x = await attach(1440, h, scale)
    await x.pg.goto(url, timeout=120000)
    await x.pg.wait_for_timeout(6000)
    return x


async def center(pg, loc):
    b = await loc.bounding_box()
    return (b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)


async def rect(pg, js):
    return await pg.evaluate(
        "()=>{const r=("
        + js
        + ").getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width,r.height]}"
    )


async def notips(pg):
    await pg.evaluate("()=>$('#hover_info_in_projections_checkbox').prop('checked',false).trigger('change')")
    await pg.wait_for_timeout(1200)


ALIGN = "()=>{const b=document.querySelector('.spatial-alignment-sidebar'); [b,...b.querySelectorAll('*')].forEach(e=>{if(e.scrollHeight>e.clientHeight+20)e.scrollTop=%s}); const e=document.querySelector('.spatial-alignment-layout');window.scrollTo({top:document.scrollingElement.scrollTop+e.getBoundingClientRect().top-70,behavior:'instant'})}"


async def builder2():
    u = [l for l in open(ROOT + "/app/builder.log") if "token=" in l][-1].split()[-1]
    x = await fresh(u, 1000)
    pg = x.pg
    r = Rec(x, "builder2")
    await arm_file(pg, ROOT + "/inputs/mouse_brain_visium.rds")
    r.cur = (1180, 760)
    await pg.mouse.move(*r.cur)
    await r.frame(8)
    r.mark("drag")
    x0, y0 = r.cur
    x1, y1 = (640, 320)
    for i in range(1, 31):
        e = sm(i / 30)
        r.cur = (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e - 40 * math.sin(math.pi * e))
        if i >= 10:
            await pg.evaluate(
                DROPJS,
                {
                    "x": r.cur[0],
                    "y": r.cur[1],
                    "types": ["dragenter", "dragover"] if i == 10 else ["dragover"],
                },
            )
        await r.frame()
    await pg.evaluate(DROPJS, {"x": x1, "y": y1, "types": ["dragover"]})
    await r.frame(5)
    r.mark("drop")
    await pg.evaluate(DROPJS, {"x": x1, "y": y1, "types": ["drop"]})
    t = time.time()
    r.cur = (700, 560)
    await pg.mouse.move(*r.cur)
    r.mark("load")
    while time.time() - t < 60:
        await r.frame()
        if await pg.get_by_role("button", name="Finish Checking").first.is_visible():
            break
        await pg.wait_for_timeout(200)
    print("load real s", round(time.time() - t, 1))
    await pg.wait_for_timeout(2000)
    r.mark("conf")
    await r.frame(62)
    s = pg.locator("summary, button, [role=button]").filter(has_text="Spatial alignment").first
    await s.scroll_into_view_if_needed()
    await s.click()
    await pg.wait_for_timeout(4000)
    await pg.evaluate(ALIGN % "0")
    await pg.wait_for_timeout(1500)
    F = await pg.evaluate(
        "()=>Shiny.shinyapp.$inputValues['builder_spatial_viewports'].imageFitViewports['__section__']"
    )
    print("fit", F)
    lab = await rect(pg, "document.querySelector('label.enhance-tissue-file-button')")
    r.cur = (lab[0] + 60, lab[1] + 150)
    await pg.mouse.move(*r.cur)
    r.mark("points")
    await r.frame(16)
    await r.move(lab[0], lab[1], 12)
    await r.click()
    await pg.set_input_files("#enhance-tissue_image_file", ROOT + "/inputs/mouse_brain_HE.jpg")
    await pg.wait_for_timeout(5000)
    r.mark("image")
    await pg.evaluate(ALIGN % "1e5")
    await pg.wait_for_timeout(1200)
    k = min((F["xmax"] - F["xmin"]) / 2000, (F["ymax"] - F["ymin"]) / 1998)
    bw = 2000 * k
    cx, cy = (F["xmin"] + F["xmax"]) / 2, (F["ymin"] + F["ymax"]) / 2
    S1 = round(2000 / 0.17211704 / bw, 3)
    DX = round(1000 / 0.17211704 - cx)
    DY = round(999 / 0.17211704 - cy)
    print("target scale", S1, "dx", DX, "dy", DY)
    fl = await rect(
        pg,
        "document.getElementById('enhance-image_flip_y').closest('label')||document.getElementById('enhance-image_flip_y')",
    )
    r.cur = (fl[0] - 40, fl[1] - 60)
    await r.frame(16)
    await r.move(fl[0], fl[1], 10)
    await r.press()
    await r.frame(2)
    await r.release()
    await pg.wait_for_timeout(900)
    r.mark("flipped")
    await r.frame(12)
    hd = await rect(
        pg,
        "document.getElementById('enhance-img_scale').closest('.shiny-input-container').querySelector('.irs-handle')",
    )
    await r.move(hd[0], hd[1], 12)
    r.down = True
    n = 26
    for i in range(1, n + 1):
        v = 1 + (S1 - 1) * sm(i / n)
        await num(pg, "enhance-img_scale", round(v, 3))
        await pg.wait_for_timeout(60)
        h2 = await rect(
            pg,
            "document.getElementById('enhance-img_scale').closest('.shiny-input-container').querySelector('.irs-handle')",
        )
        r.cur = (h2[0], h2[1])
        await r.frame()
    r.down = False
    await pg.wait_for_timeout(700)
    await r.frame(6)
    r.mark("scaled")
    for id, V1, n in (("enhance-img_dx", DX, 14), ("enhance-img_dy", DY, 22)):
        q = await rect(pg, f"document.getElementById('{id}')")
        await r.move(q[0] + q[2] / 2 - 20, q[1] + (-6 if V1 > 0 else 7), 10)
        r.down = True
        for i in range(1, n + 1):
            await num(pg, id, round(V1 * sm(i / n)))
            await pg.wait_for_timeout(50)
            await r.frame()
        r.down = False
        await pg.wait_for_timeout(600)
    await pg.wait_for_timeout(1200)
    r.mark("aligned")
    await r.move(1300, 760, 14)
    await r.frame(46)
    await shot(x, "aligned")
    print(
        await pg.evaluate(
            "()=>['img_scale','img_dx','img_dy'].map(i=>document.getElementById('enhance-'+i).value)"
        )
    )
    b = pg.get_by_role("button", name="Finish Checking")
    r.mark("finish")
    await r.move(*(await center(pg, b)), 10)
    await r.click()
    await pg.wait_for_timeout(1500)
    b = pg.get_by_role("button", name="Continue to Review")
    await b.wait_for(timeout=30000)
    await b.click()
    b = pg.get_by_role("button", name="Continue to Build")
    await b.wait_for(timeout=30000)
    await pg.wait_for_timeout(1200)
    r.mark("review")
    r.cur = await center(pg, b)
    r.cur = (r.cur[0] - 160, r.cur[1] - 40)
    await r.frame(18)
    await r.move(*(await center(pg, b)), 8)
    await r.click()
    b = pg.locator("#build")
    await b.wait_for(timeout=20000)
    await pg.wait_for_timeout(1200)
    await b.scroll_into_view_if_needed()
    await pg.wait_for_timeout(800)
    c = await center(pg, b)
    r.cur = (c[0] - 120, c[1] - 60)
    r.mark("build")
    await r.frame(10)
    await r.move(*c, 10)
    await r.click()
    t = time.time()
    r.mark("building")
    vis = "()=>[...document.querySelectorAll('button,a')].some(e=>e.offsetParent&&e.innerText.trim()==='Open App')"
    while time.time() - t < 120:
        await r.frame()
        if await pg.evaluate(vis):
            break
        await pg.wait_for_timeout(250)
    print("build real s", round(time.time() - t, 1))
    await pg.wait_for_timeout(1500)
    o = pg.get_by_role("button", name="Open App").first
    await o.scroll_into_view_if_needed()
    await pg.wait_for_timeout(600)
    r.mark("done")
    await r.frame(10)
    c = await center(pg, o)
    print("open", c)
    await r.move(*c, 14)
    await r.frame(34)
    r.save()
    await shot(x, "done2")


async def linked():
    x = await fresh(V)
    pg = x.pg
    await dataset(pg, "Mouse brain (Xenium Prime 5K)")
    await pg.evaluate("()=>$('#hover_info_in_projections_checkbox').prop('checked',false).trigger('change')")
    await pg.wait_for_timeout(1500)
    await nav(pg, "Linked views", 10)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3000)
    r = Rec(x, "linked")
    r.cur = (420, 700)
    await pg.mouse.move(*r.cur)
    await pg.wait_for_timeout(600)
    await r.frame(40)
    P = [
        (566, 574),
        (600, 572),
        (640, 566),
        (690, 560),
        (700, 580),
        (694, 612),
        (655, 630),
        (614, 642),
        (604, 626),
        (590, 606),
        (566, 592),
        (566, 574),
    ]
    await r.move(*P[0], 24)
    r.mark("lasso")
    await r.press()
    await r.path(P, 48)
    await r.release()
    await r.frame(2)
    await pg.wait_for_timeout(1500)
    r.mark("selected")
    await r.frame(6)
    await r.move(1000, 600, 34)
    await r.frame(80)
    r.mark("gene")
    clr = [e for e in await pg.get_by_role("button", name="Clear").all() if await e.is_visible()][0]
    await clr.click()
    await pg.wait_for_timeout(800)
    r.cur = (480, 107)
    await pg.mouse.move(*r.cur)
    await sel(pg, "cv-pick-color", "__gene__", 3)
    await r.frame(14)
    await pg.evaluate("()=>document.getElementById('coordviews_gene').selectize.$control_input[0].focus()")
    await pg.wait_for_timeout(500)
    await r.frame(4)
    for ch in "Rgs9":
        await pg.keyboard.type(ch)
        await pg.wait_for_timeout(500)
        await r.frame(6)
    await pg.wait_for_timeout(1200)
    await r.frame(12)
    await pg.keyboard.press("Enter")
    await pg.wait_for_timeout(300)
    await pg.evaluate("()=>document.getElementById('coordviews_gene').selectize.blur()")
    await pg.wait_for_timeout(4500)
    r.mark("expr")
    await r.frame(8)
    await r.move(760, 790, 24)
    await r.frame(100)
    r.save()
    await shot(x, "expr")


async def tour():
    """The whole website: scroll the overview page, open three pages, change the data set, open the tissue page. Loading times are left out."""
    x = await fresh(V)
    pg = x.pg
    ren = "Ren et al. COVID-19 atlas (1.46M + TCR/BCR)"
    await dataset(pg, ren, 12)
    await notips(pg)
    link = lambda v: rect(pg, f"document.querySelector('.sidebar-menu a[data-value={v}]')")
    gene = "()=>{const s=document.getElementById('expression_genes_input').selectize;s.addOption({value:'CD3D',label:'CD3D',text:'CD3D'});s.setValue(['CD3D'])}"
    for n, w in (
        ("Projection", 12),
        ("Gene expression", 10),
        ("Immune repertoire", 14),
    ):  # visit once, so that the pages are drawn when they are filmed
        await nav(pg, n, w)
        if n == "Gene expression":
            await pg.evaluate(gene)
            await pg.wait_for_timeout(4000)
    await nav(pg, "Data info", 5)
    r = Rec(x, "tour")
    r.cur = (820, 520)
    await pg.mouse.move(*r.cur)
    await r.frame(18)
    r.mark("scroll")
    n = 46
    for i in range(1, n + 1):
        await pg.evaluate(
            "(y)=>new Promise(k=>{document.querySelector('.content-wrapper').scrollTop=y;requestAnimationFrame(()=>requestAnimationFrame(k))})",
            620 * (0.5 - 0.5 * math.cos(math.pi * i / n)),
        )
        await r.frame()
    await r.frame(6)
    for v, w, h in (("overview", 7, 22), ("geneExpression", 8, 22), ("immune_repertoire", 9, 24)):
        q = await link(v)
        await r.move(130, q[1], 15)
        await r.press()
        await r.frame(2)
        await r.release()
        await pg.wait_for_timeout(w * 1000)
        r.mark(v)
        await r.frame(3)
        await r.move(700 + (v != "overview") * 60, 470, 16)
        await r.frame(h)
    q = await rect(pg, "document.getElementById('crb_file_selector').selectize.$control[0]")
    await r.move(q[0], q[1], 16)
    await r.press()
    await r.release()
    await pg.wait_for_timeout(700)
    r.mark("data")
    await r.frame(8)
    o = await rect(
        pg,
        "[...document.querySelectorAll('.selectize-dropdown .option')].find(e=>e.offsetParent&&/Xenium Prime/.test(e.innerText))",
    )
    await r.move(min(o[0], 150), o[1], 12)
    await r.frame(4)
    await r.press()
    await r.frame(2)
    await r.release()
    await pg.wait_for_timeout(12000)
    r.mark("loaded")
    await r.frame(3)
    q = await link("spatial")
    await r.move(130, q[1], 12)
    await r.press()
    await r.frame(2)
    await r.release()
    await pg.wait_for_timeout(15000)
    r.mark("spatial")
    await r.frame(4)
    await r.move(900, 430, 18)
    await r.frame(60)
    r.save()


async def allen():
    x = await fresh(V)
    pg = x.pg
    await dataset(pg, "Allen whole mouse brain MERFISH (59 sections, 3.9M)", 12)
    await nav(pg, "Spatial", 16)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3000)
    await sel(pg, "spatial_projection_grid_columns", "5", 8)
    r = Rec(x, "allen")
    r.cur = (1425, 640)
    await pg.mouse.move(*r.cur)
    await r.frame(45)
    H = await pg.evaluate(
        "()=>{const c=document.querySelector('.content-wrapper');return c.scrollHeight-c.clientHeight}"
    )
    print("scroll", H)
    r.mark("scroll")
    n = 230
    for i in range(1, n + 1):
        await pg.evaluate(
            "(y)=>new Promise(k=>{document.querySelector('.content-wrapper').scrollTop=y;requestAnimationFrame(()=>requestAnimationFrame(k))})",
            H * (0.5 - 0.5 * math.cos(math.pi * i / n)),
        )
        await pg.wait_for_timeout(60)
        await r.frame()
    r.mark("end")
    await r.frame(30)
    r.save()


async def ren():
    x = await fresh(V)
    pg = x.pg
    await dataset(pg, "Ren et al. COVID-19 atlas (1.46M + TCR/BCR)", 12)
    await pg.evaluate("()=>$('#hover_info_in_projections_checkbox').prop('checked',false).trigger('change')")
    await pg.wait_for_timeout(1500)
    await nav(pg, "Linked views", 20)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3000)
    for e in await pg.get_by_text("Expansion", exact=False).all():
        if await e.is_visible() and "bands" in (await e.inner_text()):
            await e.click()
            break
    await pg.wait_for_timeout(5000)
    r = Rec(x, "ren")
    r.cur = (400, 740)
    await pg.mouse.move(*r.cur)
    await pg.wait_for_timeout(500)
    await r.frame(45)
    P = [
        (545, 350),
        (585, 362),
        (620, 392),
        (645, 430),
        (648, 470),
        (612, 482),
        (585, 455),
        (556, 418),
        (538, 385),
        (545, 350),
    ]
    await r.move(*P[0], 22)
    r.mark("lasso")
    await r.press()
    await r.path(P, 45)
    await r.release()
    await r.frame(2)
    await pg.wait_for_timeout(3500)
    r.mark("selected")
    await r.frame(6)
    await r.move(1010, 700, 30)
    await r.frame(100)
    r.save()
    await shot(x, "ren_sel")
    t = await pg.inner_text("body")
    i = t.find("selected")
    print(t[i - 30 : i + 140])


async def genes():
    x = await fresh(V)
    pg = x.pg
    await dataset(pg, "Mouse brain (Xenium Prime 5K)")
    await notips(pg)
    await nav(pg, "Spatial", 10)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3000)
    await pg.evaluate("()=>document.getElementById('spatial_projection_background_image').selectize.clear()")
    await pg.wait_for_timeout(2000)
    await sel(pg, "spatial_projection_plot_type", "Co-expression (RGB)", 5)
    await sel(pg, "spatial_projection_rgb_layout", "separate", 5)
    r = Rec(x, "genes")
    r.cur = (500, 420)
    await pg.mouse.move(*r.cur)
    await r.frame(8)
    for ch, g in zip("rgb", ["Rgs9", "Kcng2", "Nell1"]):
        i = "spatial_projection_coexpr_" + ch
        q = await rect(pg, f"document.getElementById('{i}').selectize.$control[0]")
        await r.move(q[0], q[1], 14 if ch == "r" else 8)
        await r.press()
        await r.release()
        await pg.wait_for_timeout(500)
        await r.frame(3)
        for k in g:
            await pg.keyboard.type(k)
            await pg.wait_for_timeout(350)
            await r.frame(3)
        await pg.wait_for_timeout(900)
        await r.frame(5)
        await pg.keyboard.press("Enter")
        await pg.wait_for_timeout(3000)
        r.mark(g)
        await r.frame(16)
    await r.frame(14)
    q = await rect(
        pg,
        "(()=>{const e=document.getElementById('spatial_projection_rgb_layout');return e.selectize?e.selectize.$control[0]:e})()",
    )
    await r.move(q[0], q[1], 14)
    await r.press()
    await r.release()
    await pg.wait_for_timeout(500)
    await r.frame(5)
    o = await rect(
        pg,
        "[...document.querySelectorAll('.selectize-dropdown .option')].find(e=>e.offsetParent&&/Composite/.test(e.innerText))",
    )
    await r.move(o[0], o[1], 9)
    await r.press()
    await r.release()
    await pg.wait_for_timeout(4000)
    r.mark("composite")
    await r.frame(4)
    await r.move(1290, 700, 18)
    await r.frame(70)
    r.save()
    await shot(x, "genes_end")


async def allenz():
    x = await fresh(V, 960)
    pg = x.pg
    await dataset(pg, "Allen whole mouse brain MERFISH (59 sections, 3.9M)", 12)
    await notips(pg)
    await nav(pg, "Spatial", 16)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3000)
    names = await pg.evaluate(
        "()=>Object.keys(document.getElementById('spatial_projection_sections').selectize.options)"
    )
    i = names.index("Section 43")
    await pg.evaluate(
        "(g)=>document.getElementById('spatial_projection_sections').selectize.setValue(g)", names[i : i + 6]
    )
    await pg.wait_for_timeout(9000)
    await sel(pg, "spatial_projection_grid_columns", "3", 5)
    await pg.evaluate("()=>{const c=document.querySelector('.content-wrapper');c.scrollTop=60}")
    await pg.wait_for_timeout(800)
    r = Rec(x, "allenz")
    r.cur = (1000, 300)
    await pg.mouse.move(*r.cur)
    await r.frame(20)
    q = await rect(
        pg, "document.getElementById('spatial_projection_grid_sync_zoom').closest('.shiny-input-container')"
    )
    print("sync", q)
    await r.move(q[0] + q[2] / 2 - 18, q[1], 14)
    await r.press()
    await r.release()
    await pg.evaluate(
        "()=>{const e=document.getElementById('spatial_projection_grid_sync_zoom'); if(!e.checked)e.click()}"
    )
    await pg.wait_for_timeout(700)
    r.mark("sync")
    await r.frame(10)
    panes = await pg.evaluate(
        "()=>[...document.querySelectorAll('.cv-pane')].filter(p=>p.offsetParent).map(p=>[...p.querySelectorAll('button')].map(b=>{const r=b.getBoundingClientRect();return [(b.getAttribute('aria-label')||b.title||b.innerText).trim(),Math.round(r.x+r.width/2),Math.round(r.y+r.height/2)]}))"
    )
    print(panes[1])
    P = panes[1]
    f = lambda s: next(b for b in P if s.lower() in b[0].lower())
    z = f("zoom in")
    await r.move(z[1], z[2], 16)
    r.mark("zoom")
    for _ in range(3):
        await r.press()
        await r.frame(2)
        await r.release()
        await pg.wait_for_timeout(500)
        await r.frame(9)
    p = f("pan")
    await r.move(p[1], p[2], 8)
    await r.press()
    await r.release()
    await pg.wait_for_timeout(400)
    await r.frame(4)
    cv = await pg.evaluate(
        "()=>{const r=document.getElementById('cv-cv-b').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}"
    )
    await r.move(cv[0] + 40, cv[1] + 60, 12)
    r.mark("pan")
    await r.press()
    await r.path(
        [
            (cv[0] + 40, cv[1] + 60),
            (cv[0] + 100, cv[1] - 10),
            (cv[0] - 30, cv[1] - 60),
            (cv[0] - 110, cv[1] - 10),
        ],
        46,
    )
    await r.release()
    await pg.wait_for_timeout(500)
    await r.frame(8)
    h = f("reset")
    await r.move(h[1], h[2], 12)
    await r.press()
    await r.release()
    await pg.wait_for_timeout(700)
    r.mark("reset")
    await r.frame(10)
    e = [b for b in panes[0] if "enlarge" in b[0].lower()][0]
    await r.move(e[1], e[2], 16)
    await r.press()
    await r.frame(2)
    await r.release()
    r.mark("enlarge")
    for _ in range(14):
        await pg.wait_for_timeout(30)
        await r.frame()
    await pg.wait_for_timeout(2500)
    r.mark("large")
    await r.move(1290, 560, 16)
    await r.frame(50)
    r.save()
    await shot(x, "allenz_end")


async def speed():
    """Real time: frames are grabbed as fast as possible and shown at the moment they were taken."""
    x = await fresh(V, 810, 1.3334)
    pg = x.pg
    await dataset(pg, "Ren et al. COVID-19 atlas (1.46M + TCR/BCR)", 12)
    await notips(pg)
    await nav(pg, "Gene expression", 16)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(5000)
    await pg.evaluate(
        """()=>{window.__q=[];window.__go=(g)=>{const s=document.getElementById('expression_genes_input').selectize;const cs=[...document.querySelectorAll('canvas')].filter(c=>c.offsetParent&&c.width>300);
      const t=document.createElement('canvas');t.width=64;t.height=36;const c2=t.getContext('2d',{willReadFrequently:true});
      const h=()=>cs.map(c=>{c2.clearRect(0,0,64,36);c2.drawImage(c,0,0,64,36);const d=c2.getImageData(0,0,64,36).data;let a=0;for(let i=0;i<d.length;i++)a=(a*31+d[i])|0;return a}).join();
      const e={g,t0:Date.now(),ch:[]};window.__q.push(e);let last=h();s.addOption({value:g,label:g,text:g});s.setValue([g]);
      const f=()=>{const n=Date.now()-e.t0,k=h();if(k!==last){e.ch.push(n);last=k} if(n<1500)requestAnimationFrame(f)};requestAnimationFrame(f)}}"""
    )
    d = f"{NEW}/speed"
    os.makedirs(d, exist_ok=True)
    [os.remove(f"{d}/{f}") for f in os.listdir(d)]
    G = ["CD3D", "MS4A1", "LYZ", "NKG7"]
    T0 = time.time() * 1000
    at = [600 + 1650 * i for i in range(len(G))]
    n = 0
    fr = []
    k = 0
    while time.time() * 1000 - T0 < 600 + 1650 * len(G) + 300:
        if k < len(G) and time.time() * 1000 - T0 >= at[k]:
            await pg.evaluate("(g)=>window.__go(g)", G[k])
            k += 1
        a = time.time() * 1000
        rr = await x.cdp.send(
            "Page.captureScreenshot", {"format": "jpeg", "quality": 92, "optimizeForSpeed": True}
        )
        b = time.time() * 1000
        open(f"{d}/{n:05d}.jpg", "wb").write(base64.b64decode(rr["data"]))
        fr.append([n, round(a - T0), round(b - T0)])
        n += 1
    Q = await pg.evaluate("()=>window.__q")
    ev = [dict(g=e["g"], t=round(e["t0"] - T0), ch=e["ch"]) for e in Q]
    json.dump(dict(frames=fr, events=ev), open(f"{d}/log.json", "w"))
    print("speed frames", n, ev)


PROBE = """()=>{window.__probe=(g)=>new Promise(res=>{const s=document.getElementById('expression_genes_input').selectize;
      const cs=[...document.querySelectorAll('canvas')].filter(c=>c.offsetParent&&c.width>300);
      const t=document.createElement('canvas');t.width=64;t.height=36;const x=t.getContext('2d',{willReadFrequently:true});
      const h=()=>cs.map(c=>{x.clearRect(0,0,64,36);x.drawImage(c,0,0,64,36);const d=x.getImageData(0,0,64,36).data;let a=0;for(let i=0;i<d.length;i++)a=(a*31+d[i])|0;return a}).join();
      const h0=h();const t0=performance.now();let last=h0,ch=[];
      s.addOption({value:g,label:g,text:g});s.setValue([g]);
      const f=()=>{const n=performance.now()-t0,k=h();if(k!==last){ch.push(Math.round(n));last=k} if(n<2500)requestAnimationFrame(f);else res(ch)};requestAnimationFrame(f)})}"""


async def bench():
    x = await fresh(V, 810, 1.3334)
    pg = x.pg
    await dataset(pg, "Ren et al. COVID-19 atlas (1.46M + TCR/BCR)", 12)
    await nav(pg, "Gene expression", 16)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(5000)
    await pg.evaluate(PROBE)
    out = {}
    for (
        g
    ) in "CD4 IL7R CCR7 GZMB PRF1 CD14 FCGR3A S100A8 S100A9 CD79A CD19 IGHG1 JCHAIN MZB1 HBB PF4 CST3 FCER1A TRDC KLRB1 FOXP3 CTLA4 PDCD1 ISG15 IFI6 MKI67 TOP2A HLA-DRA ACTB MALAT1".split():
        out[g] = await pg.evaluate("(g)=>window.__probe(g)", g)
    v = sorted(c[-1] for c in out.values() if c)
    print(
        "genes",
        len(v),
        "median",
        v[len(v) // 2],
        "max",
        v[-1],
        "none",
        [g for g, c in out.items() if not c],
        out,
    )


async def built():
    x = await fresh("http://127.0.0.1:7463/")
    pg = x.pg
    await pg.wait_for_timeout(3000)
    await notips(pg)
    await pg.evaluate("()=>document.querySelector('a[data-value=coordinated_views]').click()")
    await pg.wait_for_timeout(9000)
    await pg.mouse.click(239, 405)
    await pg.wait_for_timeout(3500)
    await pg.locator("#cv-more-btn").click()
    await pg.wait_for_timeout(1200)
    await slider(pg, "cv-pct", 100)
    await slider(pg, "cv-ps", 5)
    await pg.wait_for_timeout(1500)
    await pg.mouse.click(1410, 26)
    await pg.wait_for_timeout(1500)
    r = Rec(x, "built")
    r.cur = (640, 640)
    await pg.mouse.move(*r.cur)
    await r.frame(8)
    await shot(x, "built")
    await r.move(900, 560, 30)
    await r.frame(50)
    r.save()


async def main():
    for n in sys.argv[1:]:
        t = time.time()
        try:
            await globals()[n]()
            print(n, "ok", round(time.time() - t), "s", flush=True)
        except Exception as e:
            print(n, "FAIL", repr(e)[:600], flush=True)


if __name__ == "__main__":
    asyncio.run(main())
