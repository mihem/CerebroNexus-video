"""Takes the laptop and phone pictures of the public demo for the sharing scene -> footage_new/shots/demo_lap.png, demo_phone.png"""

import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *


async def go(tag, w, h, sc, mob):
    x = await attach(w, h, sc, mob)
    pg = x.pg
    await pg.goto("https://osmzhlab.uni-muenster.de/shiny/demo/", timeout=90000)
    await pg.wait_for_timeout(12000)
    await dataset(pg, "Mouse brain (Xenium Prime 5K)", 10)
    await pg.evaluate("()=>document.querySelector('a[data-value=spatial]').click()")
    await pg.wait_for_timeout(16000)
    await pg.evaluate(
        "()=>{if(!document.body.classList.contains('sidebar-collapse')&&innerWidth>800)document.querySelector('.sidebar-toggle, [data-toggle=push-menu], [data-toggle=offcanvas]')?.click(); if(innerWidth<800)document.body.classList.remove('sidebar-open')}"
    )
    await pg.wait_for_timeout(5000)
    await shot(x, "demo_" + tag)
    await x.p.stop()


async def main():
    await go("lap", 1440, 900, 2, False)
    await go("phone", 390, 844, 3, True)


asyncio.run(main())
